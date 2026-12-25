# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantallas de los Retos (lógica en retos.py)
Galería de tomos → la página del reto → (once de oferta / tanda de penales / partido) → el final con las medallas.
El partido usa el camino del amistoso, como la Copa Alpha: aquí se aparta la carrera y se devuelve al volver.
"""
from __future__ import annotations

import json
import logging
import math
from datetime import date
from typing import Optional

import pygame

from alpha_football import retos as R, tanda as TD, torneo_libre as TL
from alpha_football.ui import laminas as L, manga as M, navegacion, pantalla_carga, partido_aparte

logger = logging.getLogger(__name__)

# Lo que es de la carrera (o de otro partido): se aparta mientras se juega uno del reto y vuelve intacto
CARRERA = ('mi_equipo', 'liga', 'equipos', 'alineacion_activa', 'datos_carrera', 'primera_division', 'segunda_division',
           'copas', 'partido_actual', 'temporada', 'jornada', 'transfer_log', 'historial', 'slot_activo', 'match_mode',
           'team_contexto', 'team_equipo_objetivo', 'team_modo_prepartido', 'amis_local', 'amis_visitante', 'amis_mio',
           'charla_previa', 'prepartido_charla', 'postpartido')
LIMPIAR = ('sim_resultado', 'prepartido_resultado', 'prepartido_paso', 'prepartido_kbd_focus', 'sim_penales_resuelto',
           'sim_penales_marcador', 'revision_once', 'revision_ok')

ORDEN = list(R.RETOS)
ANCHO_TOMO, ALTO_TOMO = 168, 308
R_SPLASH = pygame.Rect(20, 62, 700, 436)
R_CAMINO = pygame.Rect(20, 508, 700, 182)
R_HISTORIA = pygame.Rect(732, 62, 528, 128)
R_REGLAS = pygame.Rect(732, 200, 528, 116)
R_MEDALLAS = pygame.Rect(732, 326, 528, 244)
R_JUGAR = pygame.Rect(988, 632, 272, 58)
R_REINICIAR = pygame.Rect(732, 640, 240, 46)
R_AVISO_Y = pygame.Rect(732, 578, 528, 46)
R_LISTA_OFERTA = pygame.Rect(20, 146, 1240, 470)
R_ARMAR = pygame.Rect(20, 632, 220, 56)
R_BORRAR = pygame.Rect(252, 632, 220, 56)
R_LISTO = pygame.Rect(988, 632, 272, 58)
R_REPETIR = pygame.Rect(360, 634, 260, 54)
R_GALERIA = pygame.Rect(660, 634, 260, 54)
CAIDA_MS, ENTRE_MS = 420, 650
RADIO_FINAL = 46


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


def _balon(screen, centro: tuple, radio: int, lleno: bool, color=M.TINTA) -> None:
    """La dificultad se cuenta en balones."""
    x, y = int(centro[0]), int(centro[1])
    pygame.draw.circle(screen, M.PAPEL, (x, y), radio)
    pygame.draw.circle(screen, color, (x, y), radio, 2)
    if not lleno:
        return
    pygame.draw.circle(screen, color, (x, y), radio)
    pts = [(x + math.cos(math.radians(a)) * radio * .42, y + math.sin(math.radians(a)) * radio * .42) for a in range(-90, 270, 72)]
    pygame.draw.polygon(screen, M.PAPEL, pts)
    for a in range(-90, 270, 72):
        u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
        pygame.draw.line(screen, M.PAPEL, (x + u * radio * .42, y + v * radio * .42), (x + u * radio * .92, y + v * radio * .92), 1)


def _dificultad(screen, x: int, y: int, n: int, radio: int = 7, color=M.TINTA) -> None:
    for i in range(5):
        _balon(screen, (x + i * (radio * 2 + 4), y), radio, i < n, color)


FONDO_METAL = {'bronce': (105, 105, 105), 'plata': M.GRIS_CLARO, 'oro': M.ROJO}
NUMERO_METAL = {'bronce': "3", 'plata': "2", 'oro': "1"}


def _dibujo_medalla(metal: str, radio: int, ganada: bool) -> pygame.Surface:
    """Medalla en tinta: bronce gris, plata clara, oro rojo; sin ganar, apenas el hueco punteado."""
    def crear():
        w, h = radio * 2 + 8, int(radio * 3.3) + 8
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        cx, cy = w // 2, h - radio - 4
        if not ganada:
            for i in range(18):
                a = math.radians(i * 20)
                pygame.draw.arc(s, M.APAGADO, (cx - radio, cy - radio, radio * 2, radio * 2), a, a + math.radians(11), 3)
            M.texto(s, NUMERO_METAL[metal], (cx, cy + 1), int(radio * 1.25), 'titulo', M.APAGADO, 'center')
            return s
        arriba = 2
        for lado, color in ((-1, M.TINTA), (1, M.ROJO)):
            M.poligono(s, [(cx + lado * radio * .95, arriba), (cx + lado * radio * .35, arriba), (cx - lado * radio * .1, cy - radio * .55),
                           (cx + lado * radio * .45, cy - radio * .75)], color)
        pygame.draw.circle(s, M.TINTA, (cx, cy), radio)
        pygame.draw.circle(s, FONDO_METAL[metal], (cx, cy), radio - max(2, radio // 9))
        pygame.draw.circle(s, M.TINTA, (cx, cy), int(radio * .68), max(1, radio // 16))
        claro = metal != 'plata'
        M.texto(s, NUMERO_METAL[metal], (cx, cy + radio // 14), int(radio * 1.15), 'titulo', M.PAPEL if claro else M.TINTA, 'center')
        pygame.draw.arc(s, M.PAPEL, (cx - radio * .82, cy - radio * .82, radio * 1.64, radio * 1.64), math.radians(100), math.radians(165), max(2, radio // 10))
        return s
    return M.capa(('medalla reto', metal, radio, ganada), crear)


def _medalla(screen, metal: str, centro: tuple, radio: int, ganada: bool) -> None:
    s = _dibujo_medalla(metal, radio, ganada)
    screen.blit(s, s.get_rect(center=(int(centro[0]), int(centro[1] - radio * .6))))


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


def _lamina(screen, ui: dict, rid: str, rect, borde: int = M.BORDE, t: Optional[dict] = None) -> None:
    r = pygame.Rect(rect)
    meta = R.RETOS[rid]
    datos = _datos_lamina(ui, rid, t)
    clave = ('reto', rid, r.size, tuple(x['nombre'] for x in datos['clubes']), bool(datos.get('jugadores')))

    escena = meta.get('portada', meta['lamina']) if r.width < 300 else meta['lamina']     # la portada es angosta

    def crear():
        return L.dibujar(escena, datos, r.width, r.height, ORDEN.index(rid))
    try:
        screen.blit(M.capa(clave, crear), r.topleft)
    except Exception as e:
        logger.error(f"retos: no se pudo pintar la lámina de {rid}: {e}", exc_info=True)
        pygame.draw.rect(screen, M.TONO, r)
    if borde:
        pygame.draw.rect(screen, M.TINTA, r, borde)


def _aviso_o(screen, ui: dict) -> None:
    if not ui.get('aviso'):
        return
    ui.setdefault('aviso_desde', pygame.time.get_ticks())
    if pygame.time.get_ticks() - ui['aviso_desde'] < 4000:
        M.aviso(screen, ui['aviso'], (640, 600), malo=True)
    else:
        ui.pop('aviso', None)
        ui.pop('aviso_desde', None)


# ════════════════════════════════════════════════════════════ galería

def rect_tomo(i: int) -> pygame.Rect:
    return pygame.Rect(20 + (i % 7) * (ANCHO_TOMO + 10) + 1, 62 + (i // 7) * (ALTO_TOMO + 12), ANCHO_TOMO, ALTO_TOMO)


def _tomo(screen, c: dict, i: int, rid: str) -> None:
    ui, meta, r = c['ui'], R.RETOS[rid], rect_tomo(i)
    encima = r.collidepoint(c['mouse'])
    navegacion.registrar(r, meta['titulo'], principal=i == 0)
    if encima:
        pygame.draw.rect(screen, M.ROJO, r.move(5, 5))
    ganadas = R.ganadas(ui['datos'], rid)
    pygame.draw.rect(screen, M.PAPEL, r)
    lomo = pygame.Rect(r.x, r.y, 24, r.height)
    diario = rid == 'diario'
    pygame.draw.rect(screen, M.ROJO if diario else M.TINTA, lomo)
    def vertical():
        s = M.imagen_texto("HOY" if diario else f"RETO {i + 1}", 22, 'titulo', M.PAPEL)
        return pygame.transform.rotate(s, 90)
    letrero = M.capa(('lomo', i), vertical)
    screen.blit(letrero, letrero.get_rect(center=(lomo.centerx + 1, lomo.centery)))
    arte = pygame.Rect(r.x + 24, r.y, r.width - 24, 176)
    _lamina(screen, ui, rid, arte, 0)
    pygame.draw.line(screen, M.TINTA, (arte.x, arte.bottom), (arte.right, arte.bottom), 3)
    ancho = arte.width - 12
    lineas, px = M.lineas_que_caben(meta['titulo'], ancho, 19, 'negrita', 3, 14)
    y = arte.bottom + 8
    for t in lineas:
        M.texto(screen, t, (arte.centerx, y + px // 2 + 1), px, 'negrita', ancla='center')
        y += px + 2
    if diario:
        M.texto(screen, date.today().strftime('%d/%m/%Y'), (arte.centerx, r.bottom - 76), 16, 'texto', M.ROJO, 'center')
    _dificultad(screen, arte.centerx - 4 * 14 // 2 - 14, r.bottom - 58, meta['dificultad'], 6)
    for k, metal in enumerate(R.METALES):
        _medalla(screen, metal, (arte.centerx + (k - 1) * 40, r.bottom - 19), 13, ganadas[k])
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    if encima:
        pygame.draw.rect(screen, M.ROJO, r, 4)
    if all(ganadas):
        M.etiqueta(screen, "COMPLETO", (r.right - 2, r.y + 8), 15, M.ROJO, 'topright')
    elif _en_curso(ui, rid):
        M.etiqueta(screen, "A MEDIAS", (r.right - 2, r.y + 8), 15, M.TINTA, 'topright')
    if c['clic'] and r.collidepoint(c['clic']):
        ui.update(vista='reto', sel=rid)


def _vista_galeria(screen, c: dict, estado: dict) -> Optional[str]:
    ui = c['ui']
    total = R.cuantas(ui['datos'])
    frase = ("Ni una. Se empieza por algo." if not total else "La vitrina ya está dando vergüenza ajena." if total < 10
             else "Vas calentando." if total < 25 else "Eso ya es obsesión." if total < R.TOTAL_MEDALLAS else "No queda nada que demostrar.")
    M.cabecera(screen, "RETOS", c['mouse'], f"{total} de {R.TOTAL_MEDALLAS} medallas · {frase}")
    for i, rid in enumerate(ORDEN):
        _tomo(screen, c, i, rid)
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


def _duelo_camino(screen, ui: dict, t: dict, p: dict, r: pygame.Rect) -> None:
    """Los dos escudos frente a frente con lo que se juega."""
    mitad = (r.width - 90) // 2
    for k, nombre in enumerate((p['l'], p['v'])):
        eq = ui['clubes'].get(nombre)
        cx = r.x + 40 if k == 0 else r.right - 40
        M.insignia(screen, eq or nombre_a_club(nombre), (cx, r.y + 70), 58)
        x = r.x + 78 if k == 0 else r.right - 78
        M.texto(screen, nombre, (x, r.y + 70), 22, 'negrita', M.ROJO if nombre == t['mio'] else M.TINTA,
                'midleft' if k == 0 else 'midright', mitad - 70, 14)
    M.texto(screen, "VS", (r.centerx, r.y + 70), 34, 'titulo', ancla='center')
    nota = _rotulo_partido(t, p)
    if nota:
        M.texto(screen, nota, (r.centerx, r.y + 116), 19, 'negrita', M.ROJO, 'center', r.width - 24, 14)
    fuera = _fuera(t)
    if fuera:
        M.texto(screen, fuera, (r.centerx, r.y + 142), 17, 'texto', ancla='center', ancho=r.width - 24, minimo=14)


def nombre_a_club(nombre: str):
    """Para el escudo de un club que ya no está en la base."""
    from types import SimpleNamespace
    return SimpleNamespace(nombre=nombre)


def _camino(screen, c: dict, t: dict) -> None:
    """Abajo a la izquierda: a qué vas y cómo vas."""
    ui, r = c['ui'], R_CAMINO
    M.vineta(screen, r)
    rid = t['reto']
    if rid == 'penales':
        M.texto(screen, "Tandas", (r.x + 14, r.y + 22), 26, 'titulo', ancla='midleft')
        for i, rival in enumerate(t['rivales']):
            cx = r.x + 74 + i * 138
            M.insignia(screen, ui['clubes'].get(rival) or nombre_a_club(rival), (cx, r.y + 66), 46)
            portero = R.portero_de(ui['clubes'][rival]) if rival in ui['clubes'] else None
            M.texto(screen, portero.apellido if portero else rival, (cx, r.y + 106), 17, 'negrita', ancla='center', ancho=130, minimo=14)
            M.texto(screen, f"Portero {portero.overall}" if portero else "", (cx, r.y + 128), 16, color=M.GRIS, ancla='center')
            if i < len(t['tandas']):
                a, b = t['tandas'][i]
                M.etiqueta(screen, f"{a} - {b}", (cx, r.y + 158), 18, M.ROJO if a > b else M.TINTA, 'center')
            elif i == len(t['tandas']):
                M.etiqueta(screen, "SIGUE", (cx, r.y + 158), 16, M.ROJO, 'center')
            else:
                M.texto(screen, "por jugar", (cx, r.y + 158), 15, color=M.GRIS, ancla='center')
        return
    ref = R.proximo(t)
    if len(t['fechas']) == 1:
        M.texto(screen, "El partido", (r.x + 14, r.y + 20), 26, 'titulo', ancla='midleft')
        p = t['fechas'][0]['partidos'][0]
        _duelo_camino(screen, ui, t, p, r)
        return
    if rid == 'relampago':
        M.texto(screen, "La tabla", (r.x + 14, r.y + 20), 24, 'titulo', ancla='midleft')
        for x, t_ in zip((r.x + 300, r.x + 344, r.x + 396), ("PJ", "DG", "PTS")):
            M.texto(screen, t_, (x, r.y + 20), 14, 'negrita', M.GRIS, 'center')
        for i, f in enumerate(TL.tabla(t, 0)):
            y = r.y + 36 + i * 28
            mio = f['nombre'] == t['mio']
            if mio:
                pygame.draw.rect(screen, M.ROJO, (r.x + 8, y, 420, 27))
            color = M.PAPEL if mio else M.TINTA
            M.texto(screen, f"{i + 1}. {f['nombre']}", (r.x + 16, y + 13), 17, 'negrita', color, 'midleft', 262, 14)
            M.texto(screen, f['pj'], (r.x + 300, y + 13), 16, 'texto', color, 'center')
            M.texto(screen, f"{f['gf'] - f['gc']:+d}", (r.x + 344, y + 13), 16, 'texto', color, 'center')
            M.texto(screen, f['pts'], (r.x + 396, y + 13), 18, 'negrita', color, 'center')
        x = r.x + 444
        M.texto(screen, "Te toca", (x, r.y + 20), 24, 'titulo', ancla='midleft')
        if ref is not None:
            p = R.partido(t, ref)
            rival = p['v'] if p['l'] == t['mio'] else p['l']
            M.insignia(screen, ui['clubes'].get(rival) or nombre_a_club(rival), (x + 120, r.y + 82), 60)
            M.texto(screen, rival, (x + 120, r.y + 134), 19, 'negrita', ancla='center', ancho=240, minimo=14)
            M.texto(screen, ("En casa" if p['l'] == t['mio'] else "De visita") + f" · {t['fechas'][ref[0]]['nombre']}", (x + 120, r.y + 160), 15,
                    color=M.GRIS, ancla='center', ancho=240, minimo=14)
        return
    n = len(t['fechas'])
    puntos = R.puntos(R.mis_partidos(t))
    liga = rid in ('colista', 'juveniles', 'mercado')
    M.texto(screen, "Tu camino", (r.x + 14, r.y + 20), 26, 'titulo', ancla='midleft')
    resumen = (f"{puntos} puntos" if liga else f"{R._sin_goles(t)} vallas invictas" if rid == 'cerrojo' else "")
    if resumen:
        M.texto(screen, resumen, (r.right - 14, r.y + 20), 24, 'negrita', M.ROJO, 'midright')
    ancho = (r.width - 16) // n
    for i in range(n):
        p = R.mi_partido(t, i)
        caja = pygame.Rect(r.x + 8 + i * ancho + 2, r.y + 40, ancho - 4, r.height - 48)
        sigue = ref is not None and ref[0] == i
        pygame.draw.rect(screen, M.TONO if sigue else M.PAPEL, caja)
        pygame.draw.rect(screen, M.ROJO if sigue else M.TINTA, caja, 3 if sigue else 1)
        rotulo = t['fechas'][i]['nombre'].split(' de ')[0] if rid != 'gigantes' and rid != 'nacionalidad' else t['fechas'][i]['nombre']
        rotulo = f"Partido {i + 1}" if rid in ('juveniles',) else rotulo
        M.texto(screen, rotulo, (caja.centerx, caja.y + 13), 15, 'negrita', ancla='center', ancho=caja.width - 6, minimo=14)
        rival = p['v'] if p['l'] == t['mio'] else p['l']
        M.insignia(screen, ui['clubes'].get(rival) or nombre_a_club(rival), (caja.centerx, caja.y + 50), 40)
        club = ui['clubes'].get(rival)
        corto = rival if M.fuente(15, 'texto').size(rival)[0] <= caja.width - 8 else getattr(club, 'corto', rival)
        M.texto(screen, corto, (caja.centerx, caja.y + 84), 15, ancla='center', ancho=caja.width - 6, minimo=14)
        if TL.jugado(p):
            gf, gc = (p['gl'], p['gv']) if p['l'] == t['mio'] else (p['gv'], p['gl'])
            texto = f"{gf} - {gc}" + (" (pen)" if p.get('pen') else "")
            gano = gf > gc or bool(p.get('pen') and (p['pen'][0] > p['pen'][1]) == (p['l'] == t['mio']))
            M.etiqueta(screen, texto, (caja.centerx, caja.y + 112), 17, M.ROJO if gano else M.TINTA, 'center', caja.width - 6)
        else:
            M.texto(screen, "sigue" if sigue else "por jugar", (caja.centerx, caja.y + 112), 15, 'negrita' if sigue else 'texto',
                    M.ROJO if sigue else M.GRIS, 'center')


def _vista_reto(screen, c: dict, estado: dict) -> Optional[str]:
    ui, rid = c['ui'], c['ui']['sel']
    meta = R.RETOS[rid]
    t = _corrida(ui, rid)
    curso = _en_curso(ui, rid) is not None
    M.cabecera(screen, "RETOS", c['mouse'], meta['bajada'] + (f" · {date.today().strftime('%d/%m/%Y')}" if rid == 'diario' else ""))
    r = R_SPLASH
    _lamina(screen, ui, rid, r, t=t if rid == 'diario' else None)
    franja = pygame.Rect(r.x + 3, r.bottom - 94, r.width - 6, 91)
    pygame.draw.rect(screen, M.TINTA, franja)
    M.texto(screen, meta['titulo'].upper(), (franja.x + 18, franja.y + 32), 52, 'titulo', M.PAPEL, 'midleft', franja.width - 36, 26)
    M.texto(screen, "Dificultad", (franja.x + 18, franja.y + 70), 17, 'negrita', M.PAPEL, 'midleft')
    _dificultad(screen, franja.x + 108, franja.y + 71, meta['dificultad'], 9, M.ROJO)

    M.vineta(screen, R_HISTORIA, con_trama=False)
    lineas, px = M.lineas_que_caben(meta['historia'], R_HISTORIA.width - 30, 19, 'texto', 5, 15)
    for k, linea in enumerate(lineas):
        M.texto(screen, linea, (R_HISTORIA.x + 15, R_HISTORIA.y + 18 + k * 22), px, ancla='midleft')

    M.vineta(screen, R_REGLAS, con_trama=False)
    M.etiqueta(screen, "Reglas", (R_REGLAS.x + 10, R_REGLAS.y + 8), 15)
    reglas = list(meta['reglas'])
    if rid == 'diario':
        reglas += t.get('regla_dia', [])
    if t.get('figura_fuera'):
        reglas[1] = f"Fuera tu figura: {t['figura_fuera']}"
    columnas = [reglas] if len(reglas) <= 3 else [reglas[:2], reglas[2:]]
    if len(reglas) <= 3:
        for k, regla in enumerate(reglas):
            y = R_REGLAS.y + 46 + k * 23
            pygame.draw.rect(screen, M.ROJO, (R_REGLAS.x + 14, y - 4, 8, 8))
            M.texto(screen, regla, (R_REGLAS.x + 32, y), 17, ancla='midleft', ancho=R_REGLAS.width - 46, minimo=14)
    else:
        for k, regla in enumerate(reglas):
            y = R_REGLAS.y + 40 + k * 20
            pygame.draw.rect(screen, M.ROJO, (R_REGLAS.x + 14, y - 4, 8, 8))
            M.texto(screen, regla, (R_REGLAS.x + 32, y), 16, ancla='midleft', ancho=R_REGLAS.width - 46, minimo=14)

    M.vineta(screen, R_MEDALLAS, con_trama=False)
    ganadas = R.ganadas(ui['datos'], rid)
    fechas = ui['datos']['medallas'].get(rid, {})
    for k, (metal, (condicion, _f)) in enumerate(zip(R.METALES, meta['medallas'])):
        y = R_MEDALLAS.y + 8 + k * 78
        _medalla(screen, metal, (R_MEDALLAS.x + 46, y + 52), 21, ganadas[k])
        M.texto(screen, R.NOMBRE_METAL[metal].upper(), (R_MEDALLAS.x + 92, y + 22), 24, 'titulo', M.ROJO if metal == 'oro' else M.TINTA, 'midleft')
        M.texto(screen, condicion, (R_MEDALLAS.x + 92, y + 48), 19, 'negrita', ancla='midleft', ancho=R_MEDALLAS.width - 108, minimo=14)
        M.texto(screen, f"Ganada el {fechas[metal]}" if ganadas[k] else "Por ganar", (R_MEDALLAS.right - 14, y + 22), 16,
                'negrita' if ganadas[k] else 'texto', M.ROJO if ganadas[k] else M.GRIS, 'midright')
        if k < 2:
            pygame.draw.line(screen, M.PISTA, (R_MEDALLAS.x + 90, y + 74), (R_MEDALLAS.right - 12, y + 74))
    _camino(screen, c, t)

    if curso:
        if _boton(screen, c, R_REINICIAR, "¿Seguro? Borrar" if ui.get('borrar') == rid else "Empezar de cero", px=19):
            if ui.get('borrar') == rid:
                ui['datos']['curso'].pop(rid, None)
                ui.get('nueva', {}).pop(rid, None)
                ui['borrar'] = None
                _guardar(ui)
                return None
            ui['borrar'] = rid
    destino = None
    if rid == 'mercado' and not R.listo_para_jugar(t):
        texto = "ARMAR EL ONCE"
    elif rid == 'penales':
        texto = f"PATEAR TANDA {len(t['tandas']) + 1}"
    else:
        texto = "SEGUIR" if curso else "JUGAR"
    if rid == 'mercado' and R.listo_para_jugar(t) and not R.mis_partidos(t):
        if _boton(screen, c, R_REINICIAR.move(0, -54) if curso else R_REINICIAR, "Cambiar el once", px=19):
            ui.update(vista='mercado', elegidos=[_clave_of(j) for j in _once_actual(t)])
    if _boton(screen, c, R_JUGAR, texto, principal=True, px=28):
        if rid == 'mercado' and not R.listo_para_jugar(t):
            ui.update(vista='mercado', elegidos=[])
        elif rid == 'penales':
            _fijar(ui, t)
            _abrir_tanda(estado, ui, t)
        else:
            ref = R.proximo(t)
            if ref is not None:
                _fijar(ui, t)
                _guardar(ui)
                destino = jugar_partido(estado, t, ref)
    return destino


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
    M.vineta(screen, barra, con_trama=False)
    queda = R.PRESUPUESTO - gasto
    M.texto(screen, f"{gasto} de {R.PRESUPUESTO} millones", (barra.x + 16, barra.y + 24), 30, 'titulo', M.ROJO if queda < 0 else M.TINTA, 'midleft')
    M.barra(screen, (barra.x + 16, barra.y + 46, 560, 16), gasto, R.PRESUPUESTO, M.ROJO if queda < 0 else M.TINTA)
    media = sum(por_clave[k].overall for k in elegidos) / len(elegidos) if elegidos else 0
    M.texto(screen, (f"Te quedan {queda}" if queda >= 0 else f"Te pasaste {-queda}: hay que vender a alguien"), (barra.x + 600, barra.y + 24), 22,
            'negrita', M.ROJO if queda < 0 else M.TINTA, 'midleft', 420)
    M.texto(screen, f"Media del once: {media:.0f}" if elegidos else "Toca un jugador para ficharlo.", (barra.x + 600, barra.y + 52), 19,
            color=M.GRIS, ancla='midleft', ancho=420)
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
            pygame.draw.rect(screen, M.ROJO if sel else M.TONO if encima else M.PAPEL, r)
            pygame.draw.rect(screen, M.TINTA, r, 2 if sel or encima else 1)
            color = M.PAPEL if sel else M.APAGADO if caro else M.TINTA
            M.texto(screen, f"{j.nombre} {j.apellido}".strip(), (r.x + 8, r.centery), 17, 'negrita', color, 'midleft', 182, 14)
            M.texto(screen, j.overall, (r.x + 212, r.centery), 18, 'texto', color, 'center')
            M.texto(screen, f"{R.precio(j)} M", (r.right - 8, r.centery), 20, 'titulo', color, 'midright')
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
    if penales_vivo.paso(screen, d, estado, [e.key for e in c['teclas']], c['clic'], c['mouse']):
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


def rect_medalla_final(k: int) -> pygame.Rect:
    return pygame.Rect(280 + k * 260, 300, 200, 250)


def _estallido(screen, centro: tuple, radio: float, color) -> None:
    x, y = centro
    pts = []
    for i in range(24):
        a, q = math.pi * i / 12, radio * (1 if i % 2 == 0 else .72)
        pts.append((x + math.cos(a) * q, y + math.sin(a) * q))
    M.poligono(screen, pts, color)


def _vista_final(screen, c: dict, estado: dict) -> Optional[str]:
    ui, t = c['ui'], c['ui']['fin']
    rid = t['reto']
    animada = bool(estado.get('animaciones', True))
    ahora = pygame.time.get_ticks()
    if ui.get('fin_desde') is None:
        ui['fin_desde'] = ahora
    ms = ahora - ui['fin_desde'] if animada else 10 ** 9
    total = CAIDA_MS + ENTRE_MS * 3
    saltar = ms < total and (c['clic'] or any(e.key in navegacion.ACEPTAR for e in c['teclas']))
    if saltar:
        ui['fin_desde'] = ahora - total
        ms, c['clic'] = total, None
    nada = not any(t['fin'])
    escena = 'hundido' if nada else 'copa_arriba' if t['fin'][2] else 'medalla_oro'
    fondo = pygame.Rect(0, 0, M.ANCHO, M.ALTO)
    datos = _datos_lamina(ui, rid, t)
    screen.blit(M.capa(('final reto', rid, escena, tuple(x['nombre'] for x in datos['clubes'])),
                       lambda: _fondo_final(escena, datos, fondo.size, ORDEN.index(rid))), (0, 0))
    M.cabecera(screen, "RETOS", c['mouse'], R.RETOS[rid]['titulo'])
    titulo, frase = _titulo_final(t)
    banda = pygame.Rect(0, 62, M.ANCHO, 176)
    pygame.draw.rect(screen, M.TINTA, banda)
    pygame.draw.line(screen, M.PAPEL, (0, banda.y + 6), (M.ANCHO, banda.y + 6), 3)
    pygame.draw.line(screen, M.PAPEL, (0, banda.bottom - 7), (M.ANCHO, banda.bottom - 7), 3)
    M.texto(screen, titulo, (640, banda.y + 56), 84, 'titulo', M.ROJO_CLARO if t['fin'][2] else M.PAPEL, 'center', 1200, 40)
    M.texto(screen, frase, (640, banda.y + 108), 23, 'negrita', M.PAPEL, 'center', 1200, 16)
    M.texto(screen, _resultado_final(t), (640, banda.y + 142), 22, 'texto', M.GRIS_CLARO, 'center', 1200, 15)
    temblor = 0
    for k, metal in enumerate(R.METALES):
        r = rect_medalla_final(k)
        cuando = ENTRE_MS * k
        ganada = t['fin'][k]
        base = pygame.Rect(r.x, r.y + 14, r.width, r.height - 14)
        pygame.draw.rect(screen, M.PAPEL, base)
        pygame.draw.rect(screen, M.TINTA, base, M.BORDE)
        cx, cy = r.centerx, r.y + 110                 # centro de la imagen; el disco queda 30 px más abajo
        if not ganada:
            imagen = _dibujo_medalla(metal, RADIO_FINAL, False)
            screen.blit(imagen, imagen.get_rect(center=(cx, cy)))
        elif ms >= cuando:
            u = min(1.0, (ms - cuando) / CAIDA_MS)
            caida = u * u
            imagen = _dibujo_medalla(metal, RADIO_FINAL, True)
            disco = (cx, cy + 30)
            if u < 1:
                imagen = pygame.transform.rotozoom(imagen, (1 - u) * 24 * (1 if k % 2 else -1), 2.1 - 1.1 * caida)
            elif ms - cuando < CAIDA_MS + 180:
                temblor = max(temblor, 5)
                _estallido(screen, disco, 104, M.ROJO if metal == 'oro' else M.TINTA)
                _estallido(screen, disco, 84, M.PAPEL)
            else:
                _estallido(screen, disco, 70, M.TONO)
            screen.blit(imagen, imagen.get_rect(center=(cx, int(-160 + (cy + 160) * caida))))
            if animada and u >= 1 and ui.get('sonada', -1) < k:
                ui['sonada'] = k
                from alpha_football import sonidos
                sonidos.tocar('entrar' if k < 2 else 'gol_estallido')
        nombre = R.NOMBRE_METAL[metal].upper()
        M.etiqueta(screen, nombre, (cx, r.y + 28), 20, M.TINTA if ganada else M.APAGADO, 'center')
        condicion = R.RETOS[rid]['medallas'][k][0]
        lineas, px = M.lineas_que_caben(condicion, r.width - 16, 17, 'negrita', 2, 14)
        for i, linea in enumerate(lineas):
            M.texto(screen, linea, (cx, r.bottom - 34 + i * (px + 2) - (len(lineas) - 1) * 8), px, 'negrita',
                    M.TINTA if ganada else M.GRIS, 'center')
        if ganada and k in ui.get('nuevas', []) and ms >= cuando + CAIDA_MS:
            M.etiqueta(screen, "¡NUEVA!", (r.right - 2, r.y + 56), 17, M.ROJO, 'topright')
    nueva_n = R.cuantas(ui['datos'])
    pie = pygame.Rect(280, 568, 720, 42)
    pygame.draw.rect(screen, M.TINTA, pie)
    M.texto(screen, f"Llevas {nueva_n} de {R.TOTAL_MEDALLAS} medallas", pie.center, 26, 'titulo', M.PAPEL, 'center')
    if temblor and animada:
        screen.scroll(temblor if (ms // 40) % 2 else -temblor, 0)
    if ms < total:
        navegacion.modal()
        navegacion.propio()
        return None
    if _boton(screen, c, R_REPETIR, "Reintentar", px=24):
        ui.update(vista='reto', sel=rid, fin=None, sonada=-1)
    if _boton(screen, c, R_GALERIA, "Volver a los retos", principal=True, px=24):
        ui.update(vista='galeria', fin=None, sonada=-1)
    return None


def _fondo_final(escena: str, datos: dict, tam: tuple, n: int) -> pygame.Surface:
    s = L.dibujar(escena, datos, tam[0], tam[1], n)
    velo = pygame.Surface(tam, pygame.SRCALPHA)
    velo.fill((255, 255, 255, 60))
    s.blit(velo, (0, 0))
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
