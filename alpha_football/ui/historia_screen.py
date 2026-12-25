# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — UN CAPÍTULO DE TU HISTORIA
Página de manga: viñetas con globos que aparecen uno a uno y, abajo, las decisiones. Al decidir, una viñeta con lo
que pasó. Las reglas están en historias.py. Teclado: Enter sigue · ← → o 1 2 3 elegir · Esc salta el diálogo (con
las tarjetas a la vista, deja la decisión para luego).
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import historias as H
from alpha_football.ui import historia_escenas as E
from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

R_PAGINA = pygame.Rect(20, 62, 1240, 408)
R_CARTAS = pygame.Rect(20, 480, 1240, 210)
R_RESULTADO = pygame.Rect(20, 62, 760, 628)
R_TEXTO = pygame.Rect(792, 62, 468, 538)
R_CONTINUAR = pygame.Rect(886, 610, 374, 76)
R_LIBRO = pygame.Rect(440, 420, 400, 64)
ANCHOS = {1: (1240,), 2: (664, 564), 3: (444, 384, 388)}
AL = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


# ════════════════════════════════════════════════════════════ geometría
def paneles(n: int) -> list:
    x, out = R_PAGINA.x, []
    for w in ANCHOS[max(1, min(3, n))]:
        out.append(pygame.Rect(x, R_PAGINA.y, w, R_PAGINA.height))
        x += w + 12
    return out


def rect_carta(i: int, n: int) -> pygame.Rect:
    w = (R_CARTAS.width - (n - 1) * 12) // n
    return pygame.Rect(R_CARTAS.x + i * (w + 12), R_CARTAS.y, w, R_CARTAS.height)


def _nombre_de(elenco: dict, rol: str) -> str:
    return {'yo': "Tú", 'presi': "El presidente"}.get(rol) or str((elenco.get(rol) or {}).get('nombre') or '')


def globos(r: pygame.Rect, lineas: list, quienes: list, elenco: dict) -> list:
    """[(rect, nombre, líneas, px, x de la cola o None)] apilados desde abajo, en el orden en que se leen."""
    out, ancho = [], min(r.width - 24, 520)
    for rol, texto in lineas:
        partes, px = M.lineas_que_caben(texto, ancho - 26, 19, 'texto', 4, 15)
        alto = 28 + len(partes) * (px + 3) + 8
        lado = quienes.index(rol) if rol in quienes[:2] else None
        x = r.x + 12 if lado in (0, None) else r.right - 12 - ancho
        cola = None if lado is None else r.x + int(r.width * (.3 if lado == 0 else .7))
        out.append([pygame.Rect(x, 0, ancho, alto), _nombre_de(elenco, rol), partes, px, cola])
    y = r.bottom - 10
    for g in reversed(out):
        g[0].bottom = y
        y -= g[0].height + 12
    return out


def _dibujar_globo(screen, g, crece: float) -> None:
    rect, nombre, partes, px, cola = g
    r = rect.inflate(-int(rect.width * (1 - crece) * .25), -int(rect.height * (1 - crece) * .5))
    if cola is not None:
        pico = [(cola - 14, r.y + 2), (cola + 14, r.y + 2), (cola, r.y - 14)]
        pygame.draw.polygon(screen, M.PAPEL, pico)
        pygame.draw.lines(screen, M.TINTA, False, [pico[0], pico[2], pico[1]], 3)
    pygame.draw.rect(screen, M.PAPEL, r, border_radius=16)
    pygame.draw.rect(screen, M.TINTA, r, 3, border_radius=16)
    if cola is not None:
        pygame.draw.line(screen, M.PAPEL, (cola - 11, r.y + 1), (cola + 11, r.y + 1), 4)
    if crece < 1:
        return
    M.texto(screen, nombre.upper(), (rect.x + 13, rect.y + 6), 15, 'negrita', M.ROJO, ancho=rect.width - 26)
    for i, ln in enumerate(partes):
        M.texto(screen, ln, (rect.x + 13, rect.y + 27 + i * (px + 3)), px, ancho=rect.width - 24)


def _cartel(screen, r: pygame.Rect, texto: str) -> None:
    """La voz del narrador: caja de tinta arriba de la viñeta."""
    if not texto:
        return
    partes, px = M.lineas_que_caben(texto, r.width - 40, 18, 'negrita', 3, 14)
    ancho = max(M.fuente(px, 'negrita').size(p)[0] for p in partes) + 24
    caja = pygame.Rect(r.x + 8, r.y + 8, min(r.width - 16, ancho), len(partes) * (px + 3) + 14)
    pygame.draw.rect(screen, M.TINTA, caja)
    pygame.draw.rect(screen, M.PAPEL, caja.inflate(-4, -4), 1)
    for i, ln in enumerate(partes):
        M.texto(screen, ln, (caja.x + 12, caja.y + 7 + i * (px + 3)), px, 'negrita', M.PAPEL, ancho=caja.width - 18)


# ════════════════════════════════════════════════════════════ las pistas de cada decisión
NOMBRES_EFECTO = {'confianza': "Directiva", 'plata': "Caja", 'hinchada': "Hinchada", 'prensa': "Prensa",
                  'energia': "Piernas", 'progreso': "Desarrollo", 'forma': "Forma", 'lesion': "Lesión"}


def pistas(estado: dict, inst: dict, efectos: list) -> str:
    """«Vestuario ▲ · Caja ▼»: hacia dónde mueve las cosas una decisión."""
    out: dict = {}
    for ef in efectos:
        clave = ef[0]
        if clave == 'fichar':
            out["Fichaje"] = ''
            continue
        if clave == 'cantera':
            out["Cantera"] = '▲'
            continue
        valor = ef[-1]
        if not valor:
            continue
        if clave in ('moral', 'energia', 'progreso') and len(ef) == 3:
            quien = ef[1]
            j = H.jugador(estado, inst, quien) if quien in ('j', 'j2', 'j3') else None
            if clave == 'moral':
                nombre = f"Ánimo de {j.apellido or j.nombre}" if j is not None else "Vestuario"
            else:
                nombre = NOMBRES_EFECTO[clave]
        else:
            nombre = NOMBRES_EFECTO.get(clave, clave)
        out[nombre] = '▲' if valor > 0 else '▼'
    return " · ".join(f"{k} {v}".strip() for k, v in out.items())


def _dibujar_carta(screen, rect, i: int, op: dict, pista: str, elegida: bool) -> None:
    fondo, letra, suave = (M.TINTA, M.PAPEL, M.GRIS_CLARO) if elegida else (M.PAPEL, M.TINTA, M.GRIS)
    pygame.draw.rect(screen, fondo, rect)
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, rect, 4 if elegida else M.BORDE)
    sello = pygame.Rect(rect.x + 12, rect.y + 12, 34, 34)
    pygame.draw.rect(screen, M.ROJO, sello)
    M.texto(screen, str(i + 1), sello.center, 30, 'titulo', M.PAPEL, 'center')
    partes, px = M.lineas_que_caben(op['texto'], rect.width - 74, 32, 'titulo', 2, 20)
    y = rect.y + 14
    for ln in partes:
        M.texto(screen, ln, (rect.x + 58, y), px, 'titulo', letra, ancho=rect.width - 68)
        y += px - 2
    y = max(y + 8, rect.y + 62)
    partes, px = M.lineas_que_caben(op['detalle'], rect.width - 28, 18, 'texto', 3, 15)
    for ln in partes:
        M.texto(screen, ln, (rect.x + 14, y), px, 'texto', suave, ancho=rect.width - 26)
        y += px + 4
    if pista:
        partes, px = M.lineas_que_caben(pista, rect.width - 28, 16, 'negrita', 2, 14)
        y = rect.bottom - 10 - len(partes) * (px + 3)
        for ln in partes:
            M.texto(screen, ln, (rect.x + 14, y), px, 'negrita', letra, ancho=rect.width - 24)
            y += px + 3


# ════════════════════════════════════════════════════════════ estado de la pantalla
def _animado(estado: dict) -> bool:
    return bool(estado.get('animaciones', True))


def abrir(estado: dict, inst: dict) -> dict:
    cap = H.capitulo(estado, inst)
    total = sum(len(v['lineas']) for v in cap['vinetas'])
    inst['avisado'] = True
    ui = estado['historia_ui'] = {'id': inst['id'], 'cap': inst['cap'], 'capitulo': cap, 'total': total, 'foco': 0,
                                  'vistas': min(1, total) if _animado(estado) else total,
                                  'ms': pygame.time.get_ticks(), 'res': None}
    return ui


def _actual(estado: dict) -> Optional[dict]:
    """El capítulo en pantalla: el resultado recién decidido o el que sigue esperando."""
    ui = estado.get('historia_ui')
    if ui and ui.get('res'):
        return ui
    H.revisar(estado)
    inst = H.activa(estado, ui['id']) if ui else None
    if inst is not None and inst.get('listo') and inst['cap'] == ui['cap']:
        return ui
    inst = H.pendiente(estado)
    if inst is None:
        estado.pop('historia_ui', None)
        return None
    return abrir(estado, inst)


def _salir(estado: dict) -> str:
    estado.pop('historia_ui', None)
    return 'league_screen'


def _decidir(estado: dict, ui: dict, i: int) -> None:
    ops = ui['capitulo']['opciones']
    if not 0 <= i < len(ops):
        return
    res = H.decidir(estado, ui['id'], ops[i]['indice'])
    if res is None:
        estado.pop('historia_ui', None)
        return
    ui['res'], ui['ms'] = res, pygame.time.get_ticks()


# ════════════════════════════════════════════════════════════ pintar
def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()
    try:
        if not estado.get('mi_equipo'):
            return 'menu'
        ui = _actual(estado)
        mouse = pygame.mouse.get_pos()
        clic, teclas = None, []
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                teclas.append(ev.key)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                clic = ev.pos
        if ui is None:
            return _vacia(screen, estado, mouse, clic, teclas)
        if ui.get('res'):
            return _resultado(screen, estado, ui, mouse, clic, teclas)
        return _capitulo(screen, estado, ui, mouse, clic, teclas)
    except Exception as e:
        logger.error(f"Error en historia_screen: {e}", exc_info=True)
        return _salir(estado)


def _capitulo(screen, estado, ui, mouse, clic, teclas) -> Optional[str]:
    cap, inst = ui['capitulo'], H.activa(estado, ui['id'])
    ops = cap['opciones']
    listo = ui['vistas'] >= ui['total']
    if clic and M.R_VOLVER.collidepoint(clic):
        return _salir(estado)
    for k in teclas:
        if k == pygame.K_ESCAPE:
            if listo:
                return _salir(estado)
            ui['vistas'], listo = ui['total'], True
        elif not listo:
            if k in AL or k == pygame.K_RIGHT:
                ui['vistas'] += 1
                ui['ms'] = pygame.time.get_ticks()
                listo = ui['vistas'] >= ui['total']
        elif k in (pygame.K_LEFT, pygame.K_UP):
            ui['foco'] = (ui['foco'] - 1) % len(ops)
        elif k in (pygame.K_RIGHT, pygame.K_DOWN):
            ui['foco'] = (ui['foco'] + 1) % len(ops)
        elif k in AL:
            _decidir(estado, ui, ui['foco'])
            return None
        elif pygame.K_1 <= k < pygame.K_1 + len(ops):
            _decidir(estado, ui, k - pygame.K_1)
            return None
    if clic:
        if not listo:
            ui['vistas'] += 1
            ui['ms'] = pygame.time.get_ticks()
        else:
            for i in range(len(ops)):
                if rect_carta(i, len(ops)).collidepoint(clic):
                    _decidir(estado, ui, i)
                    return None
    listo = ui['vistas'] >= ui['total']

    M.papel(screen)
    M.cabecera(screen, cap['historia'], mouse, f"Capítulo {cap['numero']}: {cap['titulo']}")
    crece = 1.0 if not _animado(estado) else min(1.0, .4 + (pygame.time.get_ticks() - ui['ms']) / 200)
    club, n, contadas = inst.get('club', ''), 0, 0
    for i, (v, r) in enumerate(zip(cap['vinetas'], paneles(len(cap['vinetas'])))):
        empezada = contadas < ui['vistas']
        E.poner(screen, estado, r, v['escena'], v['quienes'], inst['elenco'], club, len(inst['log']) + i)
        if not empezada:
            sombra = pygame.Surface(r.size, pygame.SRCALPHA)
            sombra.fill((255, 255, 255, 215))
            screen.blit(sombra, r.topleft)
            pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
        else:
            _cartel(screen, r, v['cartel'])
            for g in globos(r, v['lineas'], v['quienes'], inst['elenco']):
                if contadas + n >= ui['vistas']:
                    break
                _dibujar_globo(screen, g, crece if contadas + n == ui['vistas'] - 1 else 1.0)
                n += 1
        contadas += len(v['lineas'])
        n = 0
    if listo:
        for i, op in enumerate(ops):
            r = rect_carta(i, len(ops))
            encima = r.collidepoint(mouse) and estado.get('nav_raton')
            if encima:
                ui['foco'] = i
            _dibujar_carta(screen, r, i, op, pistas(estado, inst, op['efectos']), ui['foco'] == i)
    else:
        M.tira(screen, (R_CARTAS.x, R_CARTAS.y + 70, R_CARTAS.width, 70), M.TINTA, 24)
        M.texto(screen, "Enter: seguir leyendo   ·   Esc: saltar el diálogo", R_CARTAS.center, 24, 'negrita',
                M.PAPEL, 'center', R_CARTAS.width - 60)
    return None


def _resultado(screen, estado, ui, mouse, clic, teclas) -> Optional[str]:
    res = ui['res']
    if (clic and R_CONTINUAR.collidepoint(clic)) or any(k in AL or k == pygame.K_ESCAPE for k in teclas):
        estado.pop('historia_ui', None)
        return None if H.pendiente(estado) is not None and not estado.get('volver_notif') else 'league_screen'
    cap, final = ui['capitulo'], res['final']
    M.papel(screen)
    M.cabecera(screen, cap['historia'], mouse, "Lo que pasó", r_volver=None)
    E.poner(screen, estado, R_RESULTADO, res['escena'], res['quienes'], res['elenco'], res['club'], 7)
    r = M.vineta(screen, R_TEXTO)
    y = r.y + 18
    partes, px = M.lineas_que_caben(res['eleccion'], r.width - 40, 36, 'titulo', 2, 22)
    for ln in partes:
        M.texto(screen, ln, (r.x + 20, y), px, 'titulo', ancho=r.width - 36)
        y += px - 2
    y += 14
    partes, px = M.lineas_que_caben(res['texto'], r.width - 40, 22, 'texto', 5, 16)
    for ln in partes:
        M.texto(screen, ln, (r.x + 20, y), px, ancho=r.width - 36)
        y += px + 6
    y += 8
    for linea in res['efectos'][:5 if final else 9]:
        partes, px = M.lineas_que_caben(linea, r.width - 58, 17, 'negrita', 3, 14)
        pygame.draw.rect(screen, M.ROJO, (r.x + 20, y + 4, 8, 14))
        for ln in partes:
            M.texto(screen, ln, (r.x + 38, y), px, 'negrita', ancho=r.width - 52)
            y += px + 6
    if final:
        caja = pygame.Rect(r.x + 10, r.bottom - 190, r.width - 20, 180)
        pygame.draw.rect(screen, M.TINTA, caja)
        M.texto(screen, "FIN DE LA HISTORIA", (caja.x + 16, caja.y + 10), 16, 'negrita', M.ROJO_CLARO)
        partes, px = M.lineas_que_caben(final['textos']['titulo'], caja.width - 32, 34, 'titulo', 2, 22)
        y = caja.y + 30
        for ln in partes:
            M.texto(screen, ln, (caja.x + 16, y), px, 'titulo', M.PAPEL, ancho=caja.width - 28)
            y += px - 4
        partes, px = M.lineas_que_caben(final['textos']['texto'], caja.width - 32, 17, 'texto', 4, 14)
        y += 8
        for ln in partes:
            M.texto(screen, ln, (caja.x + 16, y), px, 'texto', M.GRIS_CLARO, ancho=caja.width - 28)
            y += px + 3
    M.boton(screen, R_CONTINUAR, "Continuar", R_CONTINUAR.collidepoint(mouse), principal=True, px=38, estilo='titulo')
    return None


def _vacia(screen, estado, mouse, clic, teclas) -> Optional[str]:
    """Sin capítulos esperando: se ofrece el libro."""
    if (clic and M.R_VOLVER.collidepoint(clic)) or pygame.K_ESCAPE in teclas:
        return _salir(estado)
    if (clic and R_LIBRO.collidepoint(clic)) or any(k in AL for k in teclas):
        estado['libro_volver'] = 'league_screen'
        return 'libro_screen'
    M.papel(screen)
    M.cabecera(screen, "Historias", mouse)
    r = M.vineta(screen, pygame.Rect(240, 120, 800, 480))
    M.dibujo(screen, 'sobre', (r.centerx, r.y + 110), 120)
    M.texto(screen, "Ninguna historia espera por ti", (r.centerx, r.y + 210), 44, 'titulo', ancla='center',
            ancho=r.width - 60)
    M.texto(screen, "Juega partidos: la próxima llega sola y te avisa por el Correo.", (r.centerx, r.y + 254), 20,
            ancla='center', ancho=r.width - 60)
    M.boton(screen, R_LIBRO, "Abrir el libro de tu carrera", R_LIBRO.collidepoint(mouse), principal=True, px=24)
    return None
