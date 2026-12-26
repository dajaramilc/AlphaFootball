# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — UN CAPÍTULO DE TU HISTORIA
Página de manga a dos tintas (cada historia tiene su color y su emblema, historia_piezas.py): viñetas con globos que
salen solos uno a uno y, abajo, las decisiones boca abajo hasta que se acaba de hablar. Al decidir, una viñeta con lo que
pasó. Las reglas están en historias.py. Mientras hablan, cualquier tecla o clic lleva a la decisión sin elegir nada.
Después: ← → y Enter, o 1 2 3 · Esc la deja para luego.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import historias as H
from alpha_football.ui import botones_mando as PAD
from alpha_football.ui import dos_tintas as D
from alpha_football.ui import historia_escenas as E
from alpha_football.ui import historia_piezas as Z
from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

R_PAGINA = pygame.Rect(20, 70, 1240, 404)
R_CARTAS = pygame.Rect(20, 494, 1240, 198)
R_RESULTADO = pygame.Rect(20, 74, 748, 616)
R_TEXTO = pygame.Rect(784, 74, 476, 526)
R_CONTINUAR = pygame.Rect(886, 610, 374, 76)
R_LIBRO = pygame.Rect(440, 398, 400, 64)
ANCHOS = {1: (1240,), 2: (664, 564), 3: (444, 384, 388)}
SESGO = 16                                       # lo que se inclina el corte entre viñetas
AL = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
CALMA = 450                                      # ms sordos al salir las cartas o el resultado: un doble toque no decide


# ════════════════════════════════════════════════════════════ geometría
def paneles(n: int) -> list:
    x, out = R_PAGINA.x, []
    for w in ANCHOS[max(1, min(3, n))]:
        out.append(pygame.Rect(x, R_PAGINA.y, w, R_PAGINA.height))
        x += w + 12
    return out


def corte(i: int, n: int) -> tuple[pygame.Rect, list]:
    """La viñeta `i` con sus lados de adentro inclinados: (rect donde se pinta, puntos del corte dentro de él)."""
    r = paneles(n)[i]
    iz, de = SESGO if i else 0, SESGO if i < n - 1 else 0
    q = pygame.Rect(r.x - iz, r.y, r.width + iz + de, r.height)
    w, h = q.width - 1, q.height - 1
    return q, [(iz * 2, 0), (w, 0), (w - de * 2, h), (0, h)]


def rect_carta(i: int, n: int) -> pygame.Rect:
    w = (R_CARTAS.width - (n - 1) * 12) // n
    return pygame.Rect(R_CARTAS.x + i * (w + 12), R_CARTAS.y, w, R_CARTAS.height)


def _nombre_de(elenco: dict, rol: str) -> str:
    n = {'yo': "Tú", 'presi': "El presidente"}.get(rol) or str((elenco.get(rol) or {}).get('nombre') or '')
    return n[:1].upper() + n[1:]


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


def _dibujar_globo(screen, g, crece: float, tono=M.ROJO) -> None:
    rect, nombre, partes, px, cola = g
    r = rect.inflate(-int(rect.width * (1 - crece) * .25), -int(rect.height * (1 - crece) * .5))
    if cola is not None:
        pico = [(cola - 14, r.y + 2), (cola + 14, r.y + 2), (cola, r.y - 14)]
        pygame.draw.polygon(screen, M.PAPEL, pico)
        pygame.draw.lines(screen, M.TINTA, False, [pico[0], pico[2], pico[1]], 3)
    pygame.draw.rect(screen, M.TINTA, r.move(4, 5), border_radius=16)
    pygame.draw.rect(screen, M.PAPEL, r, border_radius=16)
    pygame.draw.rect(screen, M.TINTA, r, 3, border_radius=16)
    if cola is not None:
        pygame.draw.line(screen, M.PAPEL, (cola - 11, r.y + 1), (cola + 11, r.y + 1), 4)
    if crece < 1:
        return
    M.texto(screen, nombre, (rect.x + 13, rect.y + 5), 17, 'negrita', tono, ancho=rect.width - 26)
    for i, ln in enumerate(partes):
        M.texto(screen, ln, (rect.x + 13, rect.y + 27 + i * (px + 3)), px, ancho=rect.width - 24)


def _cartel(screen, r: pygame.Rect, texto: str, tono=M.TINTA) -> None:
    """La voz del narrador: caja de tinta arriba de la viñeta."""
    if not texto:
        return
    partes, px = M.lineas_que_caben(texto, r.width - 64, 18, 'negrita', 3, 14)
    ancho = max(M.fuente(px, 'negrita').size(p)[0] for p in partes) + 24
    caja = pygame.Rect(r.x + 24, r.y - 6, min(r.width - 40, ancho), len(partes) * (px + 3) + 14)
    pygame.draw.rect(screen, M.TINTA, caja.move(4, 5))
    pygame.draw.rect(screen, tono, caja)
    pygame.draw.rect(screen, M.TINTA, caja, 3)
    for i, ln in enumerate(partes):
        M.texto(screen, ln, (caja.x + 12, caja.y + 7 + i * (px + 3)), px, 'negrita', D.sobre(tono), ancho=caja.width - 18)


# ════════════════════════════════════════════════════════════ las pistas de cada decisión
NOMBRES_EFECTO = {'confianza': "Directiva", 'plata': "Caja", 'hinchada': "Hinchada", 'prensa': "Prensa",
                  'energia': "Piernas", 'progreso': "Desarrollo", 'forma': "Forma", 'lesion': "Lesión"}


def pistas(estado: dict, inst: dict, efectos: list) -> list:
    """[("Vestuario", '▲'), ("Caja", '▼')]: hacia dónde mueve las cosas una decisión."""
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
    return list(out.items())


def _dibujar_carta(screen, rect, i: int, op: dict, pista: list, elegida: bool, tono, vuelta: float = 1.0) -> None:
    """La decisión `i`. La elegida se levanta y toma el color de la historia; `vuelta`: de canto (0) a de frente (1)."""
    if vuelta < 1:
        ancho = max(6, round(rect.width * vuelta))
        r = pygame.Rect(rect.centerx - ancho // 2, rect.y, ancho, rect.height)
        pygame.draw.rect(screen, M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 4)
        return
    r = rect.move(0, -8) if elegida else rect
    fondo = tono if elegida else M.PAPEL
    letra = D.sobre(tono) if elegida else M.TINTA
    pygame.draw.rect(screen, M.TINTA, rect.move(5, 6))
    pygame.draw.rect(screen, fondo, r)
    if elegida:
        M.trama(screen, (r.right - 190, r.bottom - 76, 182, 68), paso=9, radio=1.8, color=(*D.oscuro(tono, .35), 170))
    pygame.draw.rect(screen, M.TINTA, r, 4)
    if elegida:
        pygame.draw.rect(screen, M.PAPEL, r.inflate(-8, -8), 2)
    M.tira(screen, (r.x + 12, r.y + 14, 46, 42), M.TINTA if elegida else tono, 10, M.TINTA)
    PAD.numero(screen, i + 1, (r.x + 35, r.y + 36), 34, M.PAPEL if elegida else D.sobre(tono), elegida)
    partes, px = M.lineas_que_caben(op['texto'], r.width - 86, 32, 'titulo', 2, 20)
    y = r.y + (20 if len(partes) == 1 else 12)
    for ln in partes:
        M.texto(screen, ln, (r.x + 70, y), px, 'titulo', letra, ancho=r.width - 80)
        y += px - 2
    y = max(y + 6, r.y + 66)
    partes, px = M.lineas_que_caben(op['detalle'], r.width - 32, 19, 'texto', 3, 15)
    for ln in partes:
        M.texto(screen, ln, (r.x + 16, y), px, 'texto', letra, ancho=r.width - 30)
        y += px + 4
    if pista:
        Z.fichas(screen, pista, r.x + 14, r.bottom - 14, r.width - 28)


def _reverso(screen, rect, hid: str) -> None:
    """La carta boca abajo, mientras hablan."""
    tono = Z.color(hid)
    pygame.draw.rect(screen, M.TINTA, rect.move(5, 6))
    pygame.draw.rect(screen, D.oscuro(tono, .45), rect)
    if rect.width < 60:                          # de canto, a media vuelta: no cabe nada adentro
        pygame.draw.rect(screen, M.TINTA, rect, 4)
        return
    M.trama(screen, rect.inflate(-20, -20), paso=12, radio=2.4, color=(*D.oscuro(tono, .1), 220))
    pygame.draw.rect(screen, M.TINTA, rect, 4)
    pygame.draw.rect(screen, D.claro(tono, .35), rect.inflate(-14, -14), 3)
    Z.poner_emblema(screen, hid, (rect.centerx, rect.centery - 16), 118)


# ════════════════════════════════════════════════════════════ estado de la pantalla
def _animado(estado: dict) -> bool:
    return bool(estado.get('animaciones', True))


def abrir(estado: dict, inst: dict) -> dict:
    cap = H.capitulo(estado, inst)
    total = sum(len(v['lineas']) for v in cap['vinetas'])
    inst['avisado'] = True
    ui = estado['historia_ui'] = {'id': inst['id'], 'cap': inst['cap'], 'capitulo': cap, 'total': total, 'foco': -1,
                                  'vistas': min(1, total) if _animado(estado) else total,
                                  'ms': pygame.time.get_ticks(), 'res': None, 'ms_cartas': None, 'entran': {}}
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


def _pausa(cap: dict, vistas: int) -> int:
    """Lo que se queda solo el último globo antes de que salga el siguiente: lo que se tarda en leerlo."""
    lineas = [t for v in cap['vinetas'] for _rol, t in v['lineas']]
    return 700 + 42 * len(lineas[max(0, min(vistas, len(lineas)) - 1)])


def _capitulo(screen, estado, ui, mouse, clic, teclas) -> Optional[str]:
    cap, inst = ui['capitulo'], H.activa(estado, ui['id'])
    ops = cap['opciones']
    listo = ui['vistas'] >= ui['total']
    if clic and M.R_VOLVER.collidepoint(clic):
        return _salir(estado)
    ahora = pygame.time.get_ticks()
    if not listo and (teclas or clic):                        # se salta lo que falta por hablar y no se elige nada
        ui.update(vistas=ui['total'], ms=ahora - 999, sordo=ahora + CALMA, raton=mouse)
        teclas, clic, listo = [], None, True
    elif not listo and ahora - ui['ms'] >= _pausa(cap, ui['vistas']):
        ui['vistas'], ui['ms'] = ui['vistas'] + 1, ahora      # el siguiente globo sale solo
        if ui['vistas'] >= ui['total']:
            ui.update(sordo=ahora + CALMA, raton=mouse)
    elif ahora < ui.get('sordo', 0):
        teclas, clic = [], None
    for k in teclas:
        if k == pygame.K_ESCAPE:
            return _salir(estado)
        elif k in (pygame.K_LEFT, pygame.K_UP):
            ui['foco'] = (max(0, ui['foco']) - 1) % len(ops)
        elif k in (pygame.K_RIGHT, pygame.K_DOWN):
            ui['foco'] = (ui['foco'] + 1) % len(ops)
        elif k in AL:
            if ui['foco'] < 0:                                # sin nada elegido, Enter solo se para en la primera
                ui['foco'] = 0
                continue
            _decidir(estado, ui, ui['foco'])
            return None
        elif pygame.K_1 <= k < pygame.K_1 + len(ops):
            _decidir(estado, ui, k - pygame.K_1)
            return None
    for i in range(len(ops)) if clic else ():
        if rect_carta(i, len(ops)).collidepoint(clic):
            _decidir(estado, ui, i)
            return None
    listo = ui['vistas'] >= ui['total']

    hid, tono = ui['id'], Z.color(ui['id'])
    vivo = _animado(estado)
    if listo and ui.get('ms_cartas') is None:
        ui['ms_cartas'] = ahora if vivo and ui['total'] > 1 else -9999
    Z.mesa(screen, hid)
    Z.cabecera(screen, hid, cap['historia'], f"Capítulo {cap['numero']}: {cap['titulo']}", mouse, cap['numero'], max(cap['numero'], Z.largo(hid)))
    pygame.draw.rect(screen, M.TINTA, R_PAGINA.inflate(16, 14).move(5, 6))
    pygame.draw.rect(screen, M.PAPEL, R_PAGINA.inflate(16, 14))
    crece = min(1.0, .4 + (ahora - ui['ms']) / 200) if vivo else 1.0
    club, contadas, encima = inst.get('club', ''), 0, []
    n = len(cap['vinetas'])
    for i, (v, r) in enumerate(zip(cap['vinetas'], paneles(n))):
        q, forma = corte(i, n)
        if contadas < ui['vistas']:
            entra = ui['entran'].setdefault(i, ahora) if vivo else None
            E.poner(screen, estado, q, v['escena'], v['quienes'], inst['elenco'], club, len(inst['log']) + i, color=tono, forma=forma,
                    ms=None if entra is None else ahora - entra)
            encima.append((r, v, contadas))
        else:
            pygame.draw.polygon(screen, D.claro(tono, .82), [(q.x + x, q.y + y) for x, y in forma])
            pygame.draw.polygon(screen, D.claro(tono, .5), [(q.x + x, q.y + y) for x, y in forma], 3)
        contadas += len(v['lineas'])
    letra = D.legible(tono)
    for r, v, desde in encima:                               # carteles y globos van encima de todas las viñetas
        _cartel(screen, r, v['cartel'], tono)
        for k, g in enumerate(globos(r, v['lineas'], v['quienes'], inst['elenco'])):
            if desde + k < ui['vistas']:
                _dibujar_globo(screen, g, crece if desde + k == ui['vistas'] - 1 else 1.0, letra)
    if listo:
        for i, op in enumerate(ops):
            r = rect_carta(i, len(ops))
            if r.collidepoint(mouse) and estado.get('nav_raton') and mouse != ui.get('raton'):
                ui['foco'] = i
            t = D.entre(ahora, ui['ms_cartas'] + i * 70, 240)
            if t < .5:
                _reverso(screen, pygame.Rect(r.centerx - round(r.width * (.5 - t)), r.y, max(6, round(r.width * (1 - 2 * t))), r.height), hid)
            else:
                _dibujar_carta(screen, r, i, op, pistas(estado, inst, op['efectos']), ui['foco'] == i, tono, t * 2 - 1)
    else:
        for i in range(len(ops)):
            _reverso(screen, rect_carta(i, len(ops)), hid)
        aviso = pygame.Rect(0, 0, 560, 42)
        aviso.midbottom = (R_CARTAS.centerx, R_CARTAS.bottom + 2)
        M.tira(screen, aviso, M.TINTA, 14, M.PAPEL)
        M.texto(screen, "Enter o clic: ir a la decisión", aviso.center, 20, 'negrita', M.PAPEL, 'center', aviso.width - 40)
    return None


def _resultado(screen, estado, ui, mouse, clic, teclas) -> Optional[str]:
    res = ui['res']
    if _animado(estado) and pygame.time.get_ticks() - ui['ms'] < CALMA:
        clic, teclas = None, []
    if (clic and R_CONTINUAR.collidepoint(clic)) or any(k in AL or k == pygame.K_ESCAPE for k in teclas):
        estado.pop('historia_ui', None)
        return None if H.pendiente(estado) is not None and not estado.get('volver_notif') else 'league_screen'
    cap, final, hid = ui['capitulo'], res['final'], ui['id']
    tono, ahora = Z.color(hid), pygame.time.get_ticks()
    total = max(cap['numero'], Z.largo(hid))
    Z.mesa(screen, hid)
    Z.cabecera(screen, hid, cap['historia'], "El final" if final else "Lo que pasó", mouse, total if final else cap['numero'], total, False)
    pygame.draw.rect(screen, M.TINTA, R_RESULTADO.move(6, 7))
    E.poner(screen, estado, R_RESULTADO, res['escena'], res['quienes'], res['elenco'], res['club'], 7, 4, color=tono,
            ms=ahora - ui['ms'] if _animado(estado) else None)
    r = R_TEXTO
    pygame.draw.rect(screen, M.TINTA, r.move(6, 7))
    pygame.draw.rect(screen, M.PAPEL, r)
    partes, px = M.lineas_que_caben(res['eleccion'], r.width - 40, 36, 'titulo', 2, 22)
    alto = 24 + len(partes) * (px - 2)
    pygame.draw.rect(screen, tono, (r.x, r.y, r.width, alto))
    pygame.draw.line(screen, M.TINTA, (r.x, r.y + alto), (r.right - 1, r.y + alto), 4)
    y = r.y + 12
    for ln in partes:
        M.texto(screen, ln, (r.x + 20, y), px, 'titulo', D.sobre(tono), ancho=r.width - 36)
        y += px - 2
    pygame.draw.rect(screen, M.TINTA, r, 4)
    y0, fin = r.y + alto + 18, (r.bottom - 212 if final else r.bottom - 14)
    for baja in range(0, 9):                                 # la letra más grande con la que cabe todo
        px, pe = max(15, 27 - baja), max(14, 21 - baja)
        cuerpo = M.lineas(res['texto'], r.width - 40, px)
        filas = [M.lineas(t, r.width - 72, pe, 'negrita') for t in res['efectos'][:5 if final else 9]]
        if y0 + len(cuerpo) * (px + 6) + 10 + sum(len(f) * (pe + 5) + 5 for f in filas) <= fin:
            break
    y = y0
    for ln in cuerpo:
        M.texto(screen, ln, (r.x + 20, y), px, ancho=r.width - 36)
        y += px + 6
    y += 10
    for partes, linea in zip(filas, res['efectos']):
        signo = Z.signo_de(linea)
        sello = pygame.Rect(r.x + 18, y - 1, 24, 23)
        pygame.draw.rect(screen, {'▲': Z.SUBE, '▼': Z.BAJA}.get(signo, Z.NEUTRO), sello)
        if signo:
            Z.flecha(screen, sello.x + 7, sello.y + 6, 10, signo == '▲', M.PAPEL)
        else:
            pygame.draw.circle(screen, M.PAPEL, sello.center, 4)
        for ln in partes:
            M.texto(screen, ln, (r.x + 52, y), pe, 'negrita', ancho=r.width - 66)
            y += pe + 5
        y += 5
    if final:
        _final(screen, r, hid, final)
        if final['tono'] == 'bueno' and _animado(estado):
            D.papelitos(screen, ahora - ui['ms'], (tono, D.claro(tono, .5), M.PAPEL, Z.ORO), 70)
    M.boton(screen, R_CONTINUAR, "Continuar", R_CONTINUAR.collidepoint(mouse), principal=True, px=38, estilo='titulo')
    return None


def _final(screen, r, hid: str, final: dict) -> None:
    """El cierre: en qué quedó la historia, con el color de cómo acabó."""
    rotulo, tono = Z.TONOS.get(final['tono'], Z.TONOS['agridulce'])
    caja = pygame.Rect(r.x + 10, r.bottom - 190, r.width - 20, 180)
    pygame.draw.rect(screen, M.TINTA, caja)
    d = M.etiqueta(screen, rotulo, (caja.x + 14, caja.y - 12), 18, tono)
    pygame.draw.rect(screen, M.PAPEL, d.inflate(4, 4), 2)
    Z.poner_emblema(screen, hid, (caja.right - 50, caja.y + 44), 84)
    partes, px = M.lineas_que_caben(final['textos']['titulo'], caja.width - 124, 34, 'titulo', 2, 22)
    y = caja.y + 24
    for ln in partes:
        M.texto(screen, ln, (caja.x + 16, y), px, 'titulo', M.PAPEL, ancho=caja.width - 118)
        y += px - 4
    y = max(y + 8, caja.y + 92)
    partes, px = M.lineas_que_caben(final['textos']['texto'], caja.width - 32, 18, 'texto', 3, 14)
    for ln in partes:
        M.texto(screen, ln, (caja.x + 16, y), px, 'texto', M.PAPEL, ancho=caja.width - 28)
        y += px + 4


def _vacia(screen, estado, mouse, clic, teclas) -> Optional[str]:
    """Sin capítulos esperando: se ofrece el libro."""
    if (clic and M.R_VOLVER.collidepoint(clic)) or pygame.K_ESCAPE in teclas:
        return _salir(estado)
    if (clic and R_LIBRO.collidepoint(clic)) or any(k in AL for k in teclas):
        estado['libro_volver'] = 'league_screen'
        return 'libro_screen'
    M.papel(screen)
    M.cabecera(screen, "Historias", mouse)
    entradas = H.libro(estado)
    for i, e in enumerate(entradas):                          # las doce, como cromos: las que faltan, en sombra
        hid, vista = e['historia']['id'], e['estado'] != 'oculta'
        c = pygame.Rect(20 + i % 6 * 208, 70 if i < 6 else 512, 200, 176)
        pygame.draw.rect(screen, Z.color(hid) if vista else D.mezcla(Z.color(hid), (128, 128, 128), .55), c)
        Z.poner_emblema(screen, hid, c.center, 132, not vista)
        pygame.draw.rect(screen, M.TINTA, c, 4)
    M.texto(screen, "Ninguna historia espera por ti", (640, 296), 52, 'titulo', ancla='center', ancho=1100)
    vistas = sum(e['estado'] != 'oculta' for e in entradas)
    M.texto(screen, f"Has vivido {vistas} de {len(entradas)}. Juega partidos: la próxima llega sola y te avisa por el Correo.", (640, 348), 21,
            ancla='center', ancho=1100)
    M.boton(screen, R_LIBRO, "Abrir el libro de tu carrera", R_LIBRO.collidepoint(mouse), principal=True, px=24)
    return None
