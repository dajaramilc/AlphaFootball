# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ciudad deportiva (Pygame)
El panorama con las siete instalaciones a la izquierda y la ficha de la elegida a la derecha.
Flechas o ratón eligen; CONSTRUIR pide confirmación. La lógica vive en ciudad.py y el dibujo en ciudad_dibujo.py.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

import pygame

from alpha_football import calendario as CAL, ciudad as C, identidad
from alpha_football.ui import ciudad_dibujo as D, manga as M, navegacion
from alpha_football.ui.theme import draw_gradient_bg

logger = logging.getLogger(__name__)

R_PANO = pygame.Rect(16, 60, D.ANCHO, D.ALTO)          # termina en y=696 (barra de atajos)
R_FICHA = pygame.Rect(944, 60, 320, 636)
R_FOTO = pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.w, 144)
R_CONSTRUIR = pygame.Rect(R_FICHA.x + 14, R_FICHA.bottom - 58, R_FICHA.w - 28, 46)
R_VENTANA = pygame.Rect(250, 62, 780, 620)
R_SI = pygame.Rect(R_VENTANA.right - 320, R_VENTANA.bottom - 62, 300, 46)
R_NO = pygame.Rect(R_VENTANA.x + 20, R_VENTANA.bottom - 62, 300, 46)
MS_AVISO = 4000


def rect_edificio(k: str) -> pygame.Rect:
    """El edificio y su rótulo, en coordenadas de pantalla."""
    cx, b, mw, alto = D.SITIOS[k]
    arriba = 12 if k == 'estadio' else max(12, b - alto) if b < 400 else b - alto + 8
    return pygame.Rect(R_PANO.x + cx - mw, R_PANO.y + arriba, 2 * mw, b + 42 - arriba)


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER), 'construir': R_CONSTRUIR, 'pano': R_PANO, 'ficha': R_FICHA,
            'edificios': {k: rect_edificio(k) for k in C.ORDEN}}


def _salir(estado: dict) -> str:
    for k in ('ciudad_confirma', 'ciudad_msg'):
        estado.pop(k, None)
    return 'league_screen'


def es_de_noche(estado: dict) -> bool:
    hora = estado.get('ciudad_hora')
    hora = datetime.now().hour if hora is None else int(hora)
    return hora >= 19 or hora < 6


def _vecino(sel: str, dx: int, dy: int) -> str:
    blancos = [{'rect': pygame.Rect(R_PANO.x + D.SITIOS[k][0] - 40, R_PANO.y + D.SITIOS[k][1] - 60, 80, 60)}
               for k in C.ORDEN]
    i = navegacion.vecino(blancos, blancos[C.ORDEN.index(sel)]['rect'], dx, dy)
    return sel if i is None else C.ORDEN[i]


def _avisar(estado: dict, texto: str, malo: bool = False) -> None:
    estado['ciudad_msg'] = (texto, pygame.time.get_ticks() + MS_AVISO, malo)


def _pedir(estado: dict, sel: str) -> None:
    ok, motivo = C.puede_construir(estado, sel)
    if ok:
        estado['ciudad_confirma'] = {'k': sel, 'si': True}
    else:
        _avisar(estado, motivo, True)


def _resolver(estado: dict, si: bool) -> None:
    conf = estado.pop('ciudad_confirma', None)
    if conf and si:
        ok, texto = C.construir(estado, conf['k'])
        _avisar(estado, texto, not ok)


def _eventos(estado: dict, sel: str) -> Optional[str]:
    """Atiende teclado y ratón. Devuelve la pantalla a la que se va, o None."""
    for ev in pygame.event.get():
        conf = estado.get('ciudad_confirma')
        if ev.type == pygame.QUIT:
            return 'menu'
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if conf:
                if R_SI.collidepoint(ev.pos):
                    _resolver(estado, True)
                elif R_NO.collidepoint(ev.pos) or not R_VENTANA.collidepoint(ev.pos):
                    _resolver(estado, False)
            elif pygame.Rect(M.R_VOLVER).collidepoint(ev.pos):
                return _salir(estado)
            elif R_CONSTRUIR.collidepoint(ev.pos):
                _pedir(estado, sel)
            else:
                # primero los de delante: tapan el pie de los de atrás
                for k in ('academia', 'entrenamiento', 'gimnasio', 'clinica', 'ojeadores', 'tienda', 'estadio'):
                    if rect_edificio(k).collidepoint(ev.pos):
                        sel = estado['ciudad_sel'] = k
                        break
        elif ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                if conf:
                    _resolver(estado, False)
                else:
                    return _salir(estado)
            elif conf:
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                    conf['si'] = not conf['si'] if ev.key == pygame.K_TAB else ev.key == pygame.K_RIGHT
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    _resolver(estado, conf['si'])
            elif ev.key in navegacion.FLECHAS:
                sel = estado['ciudad_sel'] = _vecino(sel, *navegacion.FLECHAS[ev.key])
            elif ev.key == pygame.K_TAB:
                paso = -1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1
                sel = estado['ciudad_sel'] = C.ORDEN[(C.ORDEN.index(sel) + paso) % len(C.ORDEN)]
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_c):
                _pedir(estado, sel)
    return None


# ════════════════════════════════════════════════════════════ panorama

def _niveles_dibujo(estado: dict) -> dict:
    return {k: C.nivel(estado, k) for k in C.ORDEN}


def _pips(screen, cx: int, y: int, n: int, color=M.TINTA, lado: int = 9, obra: bool = False) -> None:
    x = cx - (5 * (lado + 3) - 3) // 2
    for i in range(5):
        r = pygame.Rect(x + i * (lado + 3), y, lado, lado)
        pygame.draw.rect(screen, color if i < n else M.PAPEL, r)
        if obra and i == n:
            pygame.draw.rect(screen, M.ROJO, r)
        pygame.draw.rect(screen, color, r, 2)


def _rotulo(screen, estado: dict, k: str, elegido: bool, pedido: Optional[dict]) -> None:
    cx, b, mw, _alto = D.SITIOS[k]
    cx, b = R_PANO.x + cx, R_PANO.y + b
    info = C.INSTALACIONES[k]
    ancho = min(210, max(100, M.fuente(15, 'negrita').size(info['nombre'])[0] + 24))
    r = pygame.Rect(cx - ancho // 2, b + 3, ancho, 39)
    pygame.draw.rect(screen, M.ROJO if elegido else M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 3 if elegido else 2)
    M.texto(screen, info['nombre'], (cx, r.y + 12), 15, 'negrita', M.PAPEL if elegido else M.TINTA, 'center',
            ancho - 8, 14)
    n, en_obra = C.nivel(estado, k), C.obra_de(estado, k) is not None
    fondo = pygame.Rect(0, 0, 66, 13)
    fondo.center = (cx, r.bottom - 9)
    pygame.draw.rect(screen, M.PAPEL, fondo)
    _pips(screen, cx, r.bottom - 14, n, obra=en_obra)
    if pedido and pedido['k'] == k:
        M.etiqueta(screen, "LA PIDEN", (r.right + 4, r.centery), 14, M.ROJO, 'midleft')


def _corchetes(screen, r: pygame.Rect, t: float) -> None:
    largo = 22
    for x, y, sx, sy in ((r.left, r.top, 1, 1), (r.right, r.top, -1, 1), (r.left, r.bottom, 1, -1),
                         (r.right, r.bottom, -1, -1)):
        for grueso, color in ((8, M.PAPEL), (4, M.ROJO)):
            pygame.draw.lines(screen, color, False, [(x, y + sy * largo), (x, y), (x + sx * largo, y)], grueso)


def _panorama(screen, estado: dict, sel: str, t: float, noche: bool) -> None:
    mi = estado.get('mi_equipo')
    ficha = identidad.de(mi)
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])
    niveles = _niveles_dibujo(estado)
    antes = screen.get_clip()
    screen.set_clip(R_PANO)
    screen.blit(D.cielo(noche), R_PANO.topleft)
    for i, (y, vel) in enumerate(((22, 7.0), (78, 4.0), (48, 5.5))):
        x = (i * 340 + 80 + t * vel) % (D.ANCHO + 260) - 220
        screen.blit(D.nube(noche, i), (R_PANO.x + x, R_PANO.y + y))
    tierra, vivos = D.tierra(mi, niveles, uno, dos, noche)
    screen.blit(tierra, R_PANO.topleft)
    D.vida(screen, R_PANO.topleft, vivos, t, uno, dos, noche)
    for o in (C.asegurar(estado) or {}).get('obras', []):
        D.obra(screen, R_PANO.topleft, o['k'], C.dias_restantes(o), o['hechos'] / o['total'], t)
    pedido = C.pedido(estado)
    for k in C.ORDEN:
        _rotulo(screen, estado, k, k == sel, pedido)
    _corchetes(screen, rect_edificio(sel).clip(R_PANO.inflate(-12, -12)), t)
    # la franja de abajo: obras y lo que pide la directiva
    obras = (C.asegurar(estado) or {}).get('obras', [])
    partes = [f"{C.INSTALACIONES[o['k']]['nombre']}: faltan {C.dias_restantes(o)} d" for o in obras]
    linea = "En obra · " + "  ·  ".join(partes) if partes else "Sin obras. El capataz está jugando dominó."
    y = R_PANO.y + 619
    ancho = 560 if pedido else 890
    M.texto(screen, linea, (R_PANO.x + 14, y), 16, 'negrita', M.TINTA, 'midleft', ancho, 14)
    if pedido:
        M.texto(screen, f"La directiva pide: {C.INSTALACIONES[pedido['k']]['nombre']} nivel {pedido['a']}",
                (R_PANO.right - 14, y), 16, 'negrita', M.ROJO, 'midright', 310, 14)
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, R_PANO, 3)


# ════════════════════════════════════════════════════════════ ficha

def _figurantes(estado: dict):
    from alpha_football.ui import figuras_tinta as F, laminas as L
    mi = estado.get('mi_equipo')
    mejores = sorted(mi.jugadores, key=lambda j: -j.overall)
    a = F.persona(mejores[0], mi) if mejores else F.persona(None, mi)
    b = F.persona(mejores[1], mi) if len(mejores) > 1 else F.comparsa(a, 1)
    return a, b, L.dt_de(estado)


def _escena(k: str, a, b, dt, noche: bool):
    """La viñeta de cada instalación: un fondo pintado con gente del club."""
    from alpha_football.ui import figuras_tinta as F, laminas as L

    def pintar(c):
        fondo, zoom, cx, cy = {
            'estadio': ('tribuna_noche' if noche else 'tribuna_dia', 1.0, .5, .5),
            'entrenamiento': ('entrenamiento', 1.15, .5, .7), 'academia': ('entrenamiento', 1.5, .1, .5),
            'clinica': ('vestuario', 1.2, .5, .7), 'gimnasio': ('vestuario', 1.4, .9, .7),
            'tienda': ('sala_trofeos', 1.1, .5, .6), 'ojeadores': ('oficina', 1.15, .4, .6)}[k]
        if not L._escenario(c, fondo, (), zoom, cx, cy):
            L._escenario(c, 'tribuna_dia') or c.caja(0, 0, 960, 600, M.TONO)
        if k == 'estadio':
            F.cuerpo(c, 300, 372, 1.08, a, 'puno', boca=1)
            F.cuerpo(c, 660, 372, 1.08, b, 'festejo', boca=1)
        elif k == 'entrenamiento':
            F.cuerpo(c, 340, 350, 1.3, a, 'domina')
            F.balon(c, 438, 452, 26, 12)
            F.cuerpo(c, 700, 360, 1.2, dt, 'senala', espejo=True, boca=1)
        elif k == 'academia':
            F.cuerpo(c, 290, 410, .82, F.comparsa(a, 3), 'corre', boca=2)
            F.cuerpo(c, 500, 410, .78, F.comparsa(a, 5), 'festejo', boca=1)
            F.balon(c, 390, 510, 18, 30)
            F.cuerpo(c, 720, 360, 1.2, dt, 'cruzado', espejo=True)
        elif k == 'clinica':
            F.cuerpo(c, 380, 370, 1.3, a, 'sentado')
            F.cuerpo(c, 650, 350, 1.3, F.persona({'id': 'medico', 'nombre': 'Doctora Curita'}, '', traje=True),
                     'muestra', espejo=True, boca=2)
        elif k == 'gimnasio':
            F.cuerpo(c, 360, 372, 1.08, a, 'alza', boca=1)
            F.cuerpo(c, 640, 360, 1.18, b, 'jarra')
        elif k == 'tienda':
            F.cuerpo(c, 320, 350, 1.3, a, 'muestra', boca=2)
            F.copa(c, 600, 410, 1.3)
            F.cuerpo(c, 780, 370, 1.05, F.comparsa(a, 7), 'festejo', espejo=True, boca=2)
        else:
            F.cuerpo(c, 340, 355, 1.3, dt, 'senala')
            F.cuerpo(c, 660, 355, 1.2, F.persona({'id': 'ojeador', 'nombre': 'El ojeador'}, '', traje=True),
                     'muestra', espejo=True)
        L._orla(c, 110)
        return 480, 252
    return pintar


def _foto(screen, estado: dict, k: str, noche: bool) -> None:
    from alpha_football.ui import laminas as L
    try:
        a, b, dt = _figurantes(estado)
        clave = ('ciudad', k, noche, a.clave, b.clave, dt.clave)
        L.en_pantalla(screen, R_FOTO, clave, _escena(k, a, b, dt, noche))
        M.insignia(screen, estado.get('mi_equipo'), (R_FOTO.right - 30, R_FOTO.y + 32), 44)
    except Exception as e:
        logger.error(f"ciudad: no se pudo dibujar la viñeta de {k}: {e}", exc_info=True)
        pygame.draw.rect(screen, M.TONO, R_FOTO)


def _ficha(screen, estado: dict, sel: str, noche: bool, mouse_pos) -> None:
    info, n = C.INSTALACIONES[sel], C.nivel(estado, sel)
    r = R_FICHA
    M.vineta(screen, r)
    _foto(screen, estado, sel, noche)
    x, ancho = r.x + 14, r.w - 28
    pygame.draw.rect(screen, M.TINTA, (r.x, R_FOTO.bottom, r.w, 40))
    M.texto(screen, info['nombre'], (x, R_FOTO.bottom + 21), 30, 'titulo', M.PAPEL, 'midleft', ancho)
    y = R_FOTO.bottom + 54
    M.texto(screen, f"Nivel {n} de 5 · {info['niveles'][n - 1]}", (x, y), 16, 'negrita', M.TINTA, 'midleft', ancho, 14)
    y += 14
    for ln in M.lineas(info['hace'], ancho, 14, 'texto', 3):
        M.texto(screen, ln, (x, y), 14, 'texto', M.GRIS)
        y += 18
    y = 340
    pygame.draw.line(screen, M.TINTA, (x, y - 6), (r.right - 14, y - 6), 2)
    hoy = C.efectos(estado, sel, n)
    despues = C.efectos(estado, sel, n + 1) if n < C.NIVEL_MAX else None
    col = x + 70 if despues else r.centerx
    M.texto(screen, "HOY", (col, y + 8), 14, 'negrita', M.GRIS, 'center')
    if despues:
        M.texto(screen, f"CON NIVEL {n + 1}", (r.right - 84, y + 8), 14, 'negrita', M.ROJO, 'center')
    y += 22
    for i, (rotulo, valor) in enumerate(hoy):
        M.texto(screen, rotulo, (r.centerx, y + 7), 14, 'texto', M.GRIS, 'center', ancho)
        M.texto(screen, valor, (col, y + 27), 20, 'negrita', M.TINTA, 'center', 130, 14)
        if despues:
            M.texto(screen, "›", (r.centerx - 6, y + 25), 26, 'negrita', M.ROJO, 'center')
            M.texto(screen, despues[i][1], (r.right - 84, y + 27), 20, 'negrita', M.ROJO, 'center', 130, 14)
        y += 42
    _pie_ficha(screen, estado, sel, n, mouse_pos)


def _pie_ficha(screen, estado: dict, sel: str, n: int, mouse_pos) -> None:
    r, x, ancho = R_FICHA, R_FICHA.x + 14, R_FICHA.w - 28
    y = 510
    pygame.draw.line(screen, M.TINTA, (x, y - 8), (r.right - 14, y - 8), 2)
    obra = C.obra_de(estado, sel)
    if obra:
        falta = C.dias_restantes(obra)
        M.texto(screen, f"En obra hacia el nivel {obra['a']}", (x, y + 8), 18, 'negrita', M.ROJO, 'midleft', ancho)
        M.barra(screen, (x, y + 26, ancho, 14), obra['hechos'], obra['total'], M.ROJO)
        M.texto(screen, f"{obra['hechos']} de {obra['total']} días · faltan {falta}", (x, y + 56), 15, 'texto',
                M.TINTA, 'midleft', ancho)
        entrega = CAL.texto_fecha(C.hoy(estado) + timedelta(days=falta))
        M.texto(screen, f"Entrega: {entrega}", (x, y + 78), 15, 'negrita', M.TINTA, 'midleft', ancho)
        M.boton(screen, R_CONSTRUIR, "EN OBRA", False, activo=False, registrar=False)
        return
    if n >= C.NIVEL_MAX:
        M.texto(screen, "Al máximo.", (x, y + 12), 22, 'negrita', M.TINTA, 'midleft', ancho)
        M.parrafo(screen, "Ni el alcalde puede pedirle más a esto. Disfrútela.", (x, y + 32, ancho, 60), 15,
                  'texto', M.GRIS)
        M.boton(screen, R_CONSTRUIR, "AL MÁXIMO", False, activo=False, registrar=False)
        return
    ayuda = C.ayuda_directiva(estado, sel)
    M.texto(screen, C.dinero(C.costo(estado, sel)), (x, y + 14), 30, 'titulo', M.TINTA, 'midleft', 160)
    M.texto(screen, f"{C.dias(estado, sel)} días de obra", (r.right - 14, y + 14), 17, 'negrita', M.TINTA,
            'midright', 140)
    mant = C.mantenimiento_de(estado, sel, C.extra(estado, sel) + 1) - C.mantenimiento_de(estado, sel,
                                                                                         C.extra(estado, sel))
    M.texto(screen, f"Mantenimiento: +{C.dinero(mant)} al año", (x, y + 40), 14, 'texto', M.GRIS, 'midleft', ancho)
    if ayuda:
        M.texto(screen, f"La directiva está contenta: pone {C.dinero(ayuda)}.", (x, y + 58), 14, 'negrita', M.ROJO,
                'midleft', ancho)
    ok, motivo = C.puede_construir(estado, sel)
    if not ok:
        M.texto(screen, motivo, (x, y + 68 + (8 if ayuda else 0)), 14, 'negrita', M.ROJO, 'midleft', ancho, 14)
    M.boton(screen, R_CONSTRUIR, "CONSTRUIR (C)", R_CONSTRUIR.collidepoint(mouse_pos), activo=ok, principal=ok,
            registrar=False)


def _antes_despues(screen, estado: dict, k: str, n: int, r: pygame.Rect) -> None:
    mi = estado.get('mi_equipo')
    ficha = identidad.de(mi)
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])
    ancho = (r.w - 44) // 2
    for i, (nivel, titulo, color) in enumerate(((n, "HOY", M.TINTA), (n + 1, "ASÍ QUEDA", M.ROJO))):
        caja = pygame.Rect(r.x + i * (ancho + 44), r.y, ancho, r.h)
        pygame.draw.rect(screen, M.TONO, caja)
        try:
            dibujo = D.miniatura(k, nivel, mi, uno, dos, (ancho - 16, r.h - 34))
            screen.blit(dibujo, dibujo.get_rect(midbottom=(caja.centerx, caja.bottom - 6)))
        except Exception as e:
            logger.error(f"ciudad: sin miniatura de {k}: {e}", exc_info=True)
        pygame.draw.rect(screen, color, caja, 3)
        M.etiqueta(screen, titulo, (caja.x + 8, caja.y + 14), 15, color, 'midleft')
    M.texto(screen, "›", (r.centerx, r.centery), 52, 'negrita', M.ROJO, 'center')


def _confirmacion(screen, estado: dict, conf: dict, mouse_pos) -> None:
    k = conf['k']
    info, n = C.INSTALACIONES[k], C.nivel(estado, k)
    cuerpo = M.ventana(screen, R_VENTANA, f"Obra: {info['nombre']}")
    navegacion.propio()
    x, w = cuerpo.x, cuerpo.w
    M.texto(screen, f"Nivel {n} › nivel {n + 1}: «{info['niveles'][n]}»", (x, cuerpo.y + 8), 24, 'negrita',
            M.TINTA, 'midleft', w, 16)
    _antes_despues(screen, estado, k, n, pygame.Rect(x, cuerpo.y + 28, w, 188))
    y = cuerpo.y + 232
    for (rotulo, antes), (_r, despues) in zip(C.efectos(estado, k, n), C.efectos(estado, k, n + 1)):
        M.texto(screen, rotulo, (x, y), 17, 'texto', M.GRIS, 'midleft', 300)
        M.texto(screen, f"{antes}  ›  {despues}", (x + w, y), 19, 'negrita', M.TINTA, 'midright', w - 320, 14)
        y += 26
    y += 8
    pygame.draw.line(screen, M.TINTA, (x, y - 10), (x + w, y - 10), 2)
    precio, ayuda = C.costo(estado, k), C.ayuda_directiva(estado, k)
    saldo = int(estado['mi_equipo'].balance)
    mant = C.mantenimiento_de(estado, k, C.extra(estado, k) + 1) - C.mantenimiento_de(estado, k, C.extra(estado, k))
    filas = [("Costo", C.dinero(precio))]
    if ayuda:
        filas.append(("Pone la directiva", f"−{C.dinero(ayuda)}"))
    filas += [("Te queda en caja", C.dinero(saldo - precio + ayuda)),
              ("Tiempo", f"{C.dias(estado, k)} días (si no llueve cemento)"),
              ("Mantenimiento extra", f"{C.dinero(mant)} al año")]
    for rotulo, valor in filas:
        M.texto(screen, rotulo, (x, y + 8), 17, 'texto', M.GRIS, 'midleft', 260)
        M.texto(screen, valor, (x + w, y + 8), 19, 'negrita', M.TINTA, 'midright', w - 280, 14)
        y += 26
    M.boton(screen, R_NO, "TODAVÍA NO", not conf['si'] or R_NO.collidepoint(mouse_pos), registrar=False)
    M.boton(screen, R_SI, "CONSTRUIR", R_SI.collidepoint(mouse_pos), principal=True, registrar=False)
    foco = R_SI if conf['si'] else R_NO
    pygame.draw.rect(screen, M.TINTA, foco.inflate(12, 12), 4)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        if C.asegurar(estado) is None:
            return 'league_screen'
        C.revisar_jornada(estado)              # las obras al día antes de mirarlas
        sel = estado.get('ciudad_sel')
        if sel not in C.ORDEN:
            sel = estado['ciudad_sel'] = 'estadio'
        destino = _eventos(estado, sel)
        if destino:
            return destino
        sel = estado['ciudad_sel']
        navegacion.propio()
        mouse_pos = pygame.mouse.get_pos()
        noche = es_de_noche(estado)
        t = pygame.time.get_ticks() / 1000.0 if estado.get('animaciones', True) else 0.0
        mi = estado['mi_equipo']

        draw_gradient_bg(screen)
        obras = len(C.asegurar(estado)['obras'])
        mant = C.mantenimiento_anual(estado)
        detalle = f"{mi.nombre}  ·  Caja {C.dinero(mi.balance)}  ·  Obras {obras} de {C.MAX_OBRAS}"
        if mant:
            detalle += f"  ·  Mantenimiento {C.dinero(mant)} al año"
        M.cabecera(screen, "Ciudad deportiva", mouse_pos, detalle, mi)
        _panorama(screen, estado, sel, t, noche)
        _ficha(screen, estado, sel, noche, mouse_pos)

        conf = estado.get('ciudad_confirma')
        if conf:
            _confirmacion(screen, estado, conf, mouse_pos)
        msg = estado.get('ciudad_msg')
        if msg:
            if pygame.time.get_ticks() > msg[1]:
                estado.pop('ciudad_msg', None)
            else:
                M.aviso(screen, msg[0], (R_PANO.centerx, R_PANO.y + 28), msg[2], 18)
        return None
    except Exception as e:
        logger.error(f"Error en ciudad_screen: {e}", exc_info=True)
        return 'league_screen'
