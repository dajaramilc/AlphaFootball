# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Patrocinios (Pygame, Prensa Salmón)
Sección comercial del diario económico: los tres espacios (Camiseta, Manga, Estadio) presentados como
anuncios de periódico con su marca en grande, paga, bono y progreso dibujado; el del estadio muestra el
letrero real en 3D (estadio_vivo.lamina). Abajo, las ofertas del espacio elegido o el desglose comercial.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import ciudad, patrocinios as P
from alpha_football.ui import explicaciones as EXP
from alpha_football.ui import finanzas_comun as FC
from alpha_football.ui import logos_marcas as LOGOS
from alpha_football.ui import manga as M, mundo, navegacion, vinetas

logger = logging.getLogger(__name__)

ESPACIOS = [esp for esp, _w in P.ESPACIOS]
R_OFERTAS = pygame.Rect(24, 436, 1232, 258)        # termina en y=694 (barra de atajos en y=698)
OFERTA_Y0, OFERTA_H = 472, 72
PERFIL_TXT = {'conservadora': "Conservadora", 'equilibrada': "Equilibrada", 'ambiciosa': "Ambiciosa"}


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER), 'reputacion': pygame.Rect(812, 62, 444, 30)}


def _rect_espacio(i: int) -> pygame.Rect:
    return pygame.Rect(24 + i * 416, 108, 400, 298)


def _rect_rescindir(i: int) -> pygame.Rect:
    r = _rect_espacio(i)
    return pygame.Rect(r.right - 150, r.bottom - 42, 136, 32)


def _rects_oferta(k: int) -> dict:
    y = OFERTA_Y0 + k * OFERTA_H
    return {
        'fila': pygame.Rect(34, y, R_OFERTAS.width - 20, OFERTA_H - 6),
        'firmar': pygame.Rect(760, y + 14, 104, 38),
        'prima': pygame.Rect(872, y + 14, 104, 38),
        'n1': pygame.Rect(984, y + 14, 78, 38),
        'n2': pygame.Rect(1070, y + 14, 78, 38),
        'rechazar': pygame.Rect(1156, y + 14, 84, 38),
    }


def _salir(estado: dict) -> str:
    estado.pop('patro_msg', None)
    estado.pop('patro_confirma', None)
    return 'league_screen'


# ════════════════════════════════════════════════════════════ láminas y apoyos visuales
def _partes_estadio(estado: dict, mi, marca_override: Optional[str] = None) -> tuple:
    """Devuelve (nivel, (marca, propio)) del estadio del club, con fallback seguro."""
    nivel = 2
    try:
        from alpha_football import ciudad as C
        nivel = int(C.nivel_estadio(estado, mi) or 2)
    except Exception as e:
        logger.debug(f"patrocinios: no se pudo leer el nivel del estadio: {e}")
    marca, propio = '', 'La Cancha'
    try:
        from alpha_football import estadios
        marca, propio = estadios.partes(estado, mi)
    except Exception as e:
        logger.debug(f"patrocinios: no se pudo leer el nombre del estadio: {e}")
    if marca_override is not None:
        marca = str(marca_override)
    return nivel, (marca, propio)


def _dibujar_estadio(screen: pygame.Surface, rect: pygame.Rect, estado: dict, mi,
                     marca_override: Optional[str] = None) -> None:
    """Dibuja la lámina del estadio con su letrero usando el hilo de vinetas.py para mantener < 8 ms."""
    r = pygame.Rect(rect)
    nivel, partes = _partes_estadio(estado, mi, marca_override)
    try:
        from alpha_football.ui import estadio_vivo as EV
        clave = ('patro_estadio', getattr(mi, 'nombre', ''), nivel, partes, r.size)
        if clave not in M._CAPAS:
            vinetas.encargar(clave, lambda: M.capa(clave, lambda: EV.lamina(mi, nivel, partes, r.size)), 0)
            pygame.draw.rect(screen, FC.CREMA, r)
            M.texto(screen, ' '.join(p for p in partes if p) or "Tu estadio",
                    r.center, 22, 'titulo', FC.SEPIA, 'center', r.width - 16, 16)
        else:
            img = M.capa(clave, lambda: EV.lamina(mi, nivel, partes, r.size))
            screen.blit(img, r)
    except Exception as e:
        logger.error(f"No se pudo dibujar la lámina del estadio en Patrocinios: {e}")
        pygame.draw.rect(screen, FC.CREMA, r)
        M.texto(screen, ' '.join(p for p in partes if p) or "Estadio",
                r.center, 22, 'titulo', M.TINTA, 'center', r.width - 16, 16)
    pygame.draw.rect(screen, M.TINTA, r, 2)


def _dibujar_camiseta_vacia(screen: pygame.Surface, rect: pygame.Rect, mi, esp: str) -> None:
    """Camiseta del club en un recuadro de anuncio libre (sin desbordes en cajas altas o bajas)."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, FC.CREMA, r)
    pygame.draw.rect(screen, FC.LINEA, r, 1)
    grande = r.height >= 140
    img = None
    try:
        from alpha_football.ui import camiseta
        alto = min(108, r.height - 62) if grande else min(86, max(48, r.height - 16))
        clave = ('patro_camiseta', getattr(mi, 'nombre', ''), alto)
        img = M.capa(clave, lambda: camiseta.camiseta(mi, alto))
    except Exception as e:
        logger.debug(f"No se pudo dibujar la camiseta en Patrocinios: {e}")
    if grande:
        if img is not None:
            screen.blit(img, img.get_rect(center=(r.centerx, r.y + (r.height - 46) // 2 + 4)))
        M.texto(screen, "ESPACIO LIBRE", (r.centerx, r.bottom - 38), 24, 'titulo', M.ROJO, 'center', r.width - 16, 16)
        M.texto(screen, "Tu marca aquí" if esp == 'camiseta' else "Manga disponible",
                (r.centerx, r.bottom - 16), 16, 'negrita', FC.SEPIA, 'center', r.width - 16, FC.minimo(14))
        return
    tx = r.x + 16
    if img is not None:
        cx = r.x + 14 + img.get_width() // 2
        screen.blit(img, img.get_rect(center=(cx, r.centery)))
        tx = r.x + img.get_width() + 26
    tw = max(40, r.right - tx - 10)
    M.texto(screen, "ESPACIO LIBRE", (tx, r.centery - 14), 22, 'titulo', M.ROJO, 'midleft', tw, 16)
    M.texto(screen, "Tu marca aquí" if esp == 'camiseta' else "Manga disponible",
            (tx, r.centery + 12), 16, 'negrita', FC.SEPIA, 'midleft', tw, FC.minimo(14))


def _etiqueta_progreso(estado: dict, contrato: dict, frac: float) -> str:
    """Texto corto del avance del objetivo (p. ej. '3/8', '2º/4º', '✓' o '50%')."""
    try:
        obj = contrato.get('objetivo') or {}
        tipo, meta = obj.get('tipo'), obj.get('meta')
        actual = P._valor_actual(estado, tipo)
        if tipo in ('goles', 'local', 'u21'):
            return "✓" if int(actual or 0) >= int(meta or 0) else f"{int(actual or 0)}/{int(meta or 0)}"
        if tipo == 'posicion':
            return f"{int(actual or 0)}º (meta {int(meta or 0)}º)"
        if tipo == 'copa':
            return str(actual) if actual else "Sin jugar"
    except Exception as e:
        logger.debug(f"No se pudo formatear el progreso de patrocinio: {e}")
    return f"{round(frac * 100)}%"


def _proxima_ventana_txt(estado: dict) -> str:
    """Cuándo vuelven a llegar ofertas de patrocinadores."""
    try:
        from alpha_football import temporada as T
        dias = T.dias_para_cierre(estado)
        if dias is not None:
            return "La ventana está abierta: si llegan nuevas marcas aparecerán aquí."
        falta = (T.proxima_apertura(estado) - T.fecha(estado)).days
        if falta > 0:
            return f"La próxima ventana abre en {falta} día{'s' if falta != 1 else ''}."
    except Exception as e:
        logger.debug(f"patrocinios: no se pudo leer la próxima ventana: {e}")
    return "Las ofertas llegan al abrir la ventana de inicio o de invierno."


# ════════════════════════════════════════════════════════════ tarjetas de espacios
def _dibujar_espacio(screen: pygame.Surface, estado: dict, mi, i: int, esp: str,
                     contrato: Optional[dict], ofertas_esp: list, elegido: bool,
                     confirma: Optional[str], n_jornadas: int, mouse_pos,
                     oferta_destacada: Optional[dict]) -> None:
    """Anuncio de periódico para uno de los tres espacios (Camiseta, Manga o Estadio)."""
    r = _rect_espacio(i)
    navegacion.registrar(r, P.NOMBRE_ESPACIO[esp], principal=elegido)
    mundo.hoja(screen, FC.SECCION, r, M.PAPEL, elegida=elegido)

    # Cabezal tipo sección clasificada
    cab = pygame.Rect(r.x, r.y, r.width, 34)
    pygame.draw.rect(screen, M.TINTA if elegido else FC.CREMA, cab)
    if not elegido:
        pygame.draw.line(screen, M.TINTA, (cab.x, cab.bottom - 1), (cab.right, cab.bottom - 1), 2)
    M.texto(screen, P.NOMBRE_ESPACIO[esp].upper(), (cab.x + 14, cab.centery + 1), 24, 'titulo',
            M.PAPEL if elegido else M.TINTA, 'midleft', 160, 18)

    n_of = len(ofertas_esp)
    if n_of:
        M.etiqueta(screen, f"{n_of} oferta{'s' if n_of != 1 else ''}", (cab.right - 10, cab.centery),
                   15, M.ROJO, 'midright')
    elif contrato:
        perfil = PERFIL_TXT.get(contrato['perfil'], contrato['perfil'])
        M.texto(screen, perfil, (cab.right - 12, cab.centery),
                15, 'negrita', M.PAPEL if elegido else FC.SEPIA, 'midright', 140, FC.minimo(14))

    x, ancho = r.x + 14, r.width - 28
    y_vis = r.y + 42

    # --- Espacio libre (sin contrato) ---
    if not contrato:
        r_vis = pygame.Rect(x, y_vis, ancho, 110)
        if esp == 'estadio':
            marca_prev = oferta_destacada['marca'] if (elegido and oferta_destacada) else ''
            _dibujar_estadio(screen, r_vis, estado, mi, marca_override=marca_prev)
            if marca_prev:
                M.etiqueta(screen, f"Vista previa: {marca_prev}", (r_vis.x + 6, r_vis.y + 6), 14, M.TINTA, 'topleft')
        else:
            _dibujar_camiseta_vacia(screen, r_vis, mi, esp)

        pierde = P.valor_referencia(estado, esp) // n_jornadas
        M.texto(screen, "Aquí no paga ni la tienda del barrio.", (x, y_vis + 132), 20, 'titulo',
                M.TINTA, 'midleft', ancho, 16)
        M.texto(screen, f"Dejas de cobrar {FC.dinero(pierde)} cada fecha.", (x, y_vis + 158), 17, 'negrita',
                M.ROJO, 'midleft', ancho, FC.minimo(14))
        pie = ("Elige una oferta abajo para firmar hoy." if n_of
               else "Llegan ofertas al abrir la ventana de pases.")
        M.texto(screen, pie, (x, y_vis + 186), 16, 'texto', FC.SEPIA, 'midleft', ancho, FC.minimo(14))
        return

    # --- Espacio con contrato vigente (anuncio de periódico) ---
    r_vis = pygame.Rect(x, y_vis, ancho, 102)
    if esp == 'estadio':
        _dibujar_estadio(screen, r_vis, estado, mi)
        # Placa con el logo de la marca en la esquina superior derecha del estadio
        placa = pygame.Rect(r_vis.right - 114, r_vis.y + 6, 108, 34)
        pygame.draw.rect(screen, M.PAPEL, placa)
        pygame.draw.rect(screen, M.TINTA, placa, 2)
        s_mini = LOGOS.logo(contrato['marca'], placa.width - 10, placa.height - 6, 'color')
        screen.blit(s_mini, s_mini.get_rect(center=placa.center))
    else:
        pygame.draw.rect(screen, FC.CREMA, r_vis)
        pygame.draw.rect(screen, M.TINTA, r_vis, 2)
        pygame.draw.rect(screen, FC.LINEA, r_vis.inflate(-6, -6), 1)
        s = LOGOS.logo(contrato['marca'], r_vis.width - 28, r_vis.height - 18, 'color')
        screen.blit(s, s.get_rect(center=r_vis.center))

    # Paga fija (grande) + bono + rubro
    y_paga = y_vis + 124
    M.texto(screen, f"{FC.dinero(contrato['fijo'])}/año", (x, y_paga), 34, 'titulo', M.TINTA, 'midleft', 196, 22)
    M.texto(screen, f"+ Bono {FC.dinero(contrato['bono'])}", (x + ancho, y_paga + 2), 17, 'negrita',
            FC.SEPIA, 'midright', ancho - 200, FC.minimo(14))
    sub = f"{contrato['marca']} · {contrato['rubro'].capitalize()}"
    M.texto(screen, sub, (x, y_paga + 24), 15, 'texto', FC.SEPIA, 'midleft', ancho, FC.minimo(14))

    # Objetivo y progreso dibujado
    y_obj = y_paga + 46
    M.texto(screen, contrato['objetivo']['texto'], (x, y_obj), 16, 'negrita', M.TINTA, 'midleft', ancho, FC.minimo(14))
    frac = P.progreso(estado, contrato)
    etq_p = _etiqueta_progreso(estado, contrato, frac)
    w_etq = min(116, M.fuente(15, 'negrita').size(etq_p)[0] + 10)
    M.barra(screen, (x, y_obj + 14, ancho - w_etq - 6, 12), frac, 1.0, M.TINTA, FC.CREMA)
    M.texto(screen, etq_p, (x + ancho, y_obj + 20), 15, 'negrita',
            M.TINTA if frac >= 1.0 else FC.SEPIA, 'midright', w_etq, FC.minimo(14))

    # Pie: años restantes + botón RESCINDIR
    rr = _rect_rescindir(i)
    anios = int(contrato.get('anios', 1))
    M.texto(screen, f"Le queda{'n' if anios != 1 else ''} {anios} año{'s' if anios != 1 else ''}",
            (x, rr.centery), 17, 'negrita', M.ROJO if anios <= 1 else M.TINTA, 'midleft', rr.x - x - 10, FC.minimo(14))
    M.boton(screen, rr, "CONFIRMAR" if confirma == esp else "RESCINDIR",
            rr.collidepoint(mouse_pos), principal=confirma == esp, px=16)


# ════════════════════════════════════════════════════════════ zona inferior (ofertas o estado comercial)
def _dibujar_vacio_ofertas(screen: pygame.Surface, estado: dict, mi, espacio: str,
                           contrato: Optional[dict], rep: int, confirma: Optional[str]) -> None:
    """Cuando no hay ofertas: desglose útil del contrato activo o guía comercial si el espacio está libre."""
    r = pygame.Rect(R_OFERTAS.x + 14, R_OFERTAS.y + 42, R_OFERTAS.width - 28, R_OFERTAS.height - 52)
    n_j = max(1, int(getattr(estado.get('liga'), 'num_jornadas', 22) or 22))
    mult = P.mult_reputacion(rep)

    if contrato:
        # Lado izquierdo: escaparate del contrato vigente
        vis = pygame.Rect(r.x, r.y + 4, 320, r.height - 8)
        if espacio == 'estadio':
            _dibujar_estadio(screen, vis, estado, mi)
        else:
            pygame.draw.rect(screen, FC.CREMA, vis)
            pygame.draw.rect(screen, M.TINTA, vis, 2)
            s = LOGOS.logo(contrato['marca'], vis.width - 36, vis.height - 44, 'color')
            screen.blit(s, s.get_rect(center=(vis.centerx, vis.centery - 8)))
            M.texto(screen, f"Patrocinador oficial de {P.NOMBRE_ESPACIO[espacio].lower()}",
                    (vis.centerx, vis.bottom - 16), 15, 'negrita', FC.SEPIA, 'center', vis.width - 16, FC.minimo(14))

        # Centro: números claros del contrato actual
        cx, cw = vis.right + 28, 460
        art = "el" if espacio == 'estadio' else "la"
        M.texto(screen, "Este espacio ya tiene dueño.", (cx, r.y + 24), 32, 'titulo', M.TINTA, 'midleft', cw, 22)
        M.texto(screen, f"{contrato['marca']} ocupa {art} {P.NOMBRE_ESPACIO[espacio].lower()} y te paga cada fecha.",
                (cx, r.y + 52), 17, 'negrita', FC.SEPIA, 'midleft', cw, FC.minimo(14))
        cobro_j = int(int(contrato['fijo']) // n_j * ciudad.factor(estado, 'patrocinio'))      # como lo paga el motor
        multa = P.multa_rescision(estado, espacio)
        datos = (
            ("Cobras por fecha", FC.dinero(cobro_j), M.TINTA),
            ("Bono si cumples", FC.dinero(contrato['bono']), M.TINTA),
            ("Multa por rescindir hoy", f"{FC.dinero(multa)} y {P.REP_RESCISION} rep.", M.ROJO),
        )
        for idx, (etq, val, col) in enumerate(datos):
            dy = r.y + 88 + idx * 34
            M.texto(screen, etq, (cx, dy), 16, 'texto', FC.SEPIA, 'midleft', 220, FC.minimo(14))
            M.texto(screen, val, (cx + cw, dy), 18, 'negrita', col, 'midright', 230, FC.minimo(14))
            pygame.draw.line(screen, FC.LINEA, (cx, dy + 15), (cx + cw, dy + 15), 1)

        # Derecha: aviso editorial de qué hacer si quieres cambiar de marca
        dx = cx + cw + 28
        dw = r.right - dx
        nota = pygame.Rect(dx, r.y + 10, dw, r.height - 20)
        pygame.draw.rect(screen, FC.CREMA, nota)
        pygame.draw.rect(screen, M.ROJO if confirma == espacio else M.TINTA, (nota.x, nota.y, 5, nota.height))
        tit_n = "¿Rompes el trato?" if confirma == espacio else "¿Quieres otra marca?"
        M.texto(screen, tit_n, (nota.x + 16, nota.y + 26), 24, 'titulo',
                M.ROJO if confirma == espacio else M.TINTA, 'midleft', dw - 24, 18)
        cuerpo = ("Pulsa CONFIRMAR arriba (o Enter) para rescindir ahora, o ESC para dejarlo como está."
                  if confirma == espacio
                  else "Rescinde arriba (tecla X) si quieres liberar el espacio. Las nuevas ofertas llegan en la próxima ventana.")
        M.parrafo(screen, cuerpo, (nota.x + 16, nota.y + 46, dw - 26, nota.height - 56), 16, 'negrita', M.TINTA)
        return

    # Espacio libre sin ofertas todavía
    vis = pygame.Rect(r.x, r.y + 4, 300, r.height - 8)
    if espacio == 'estadio':
        _dibujar_estadio(screen, vis, estado, mi, marca_override='')
    else:
        _dibujar_camiseta_vacia(screen, vis, mi, espacio)

    cx = vis.right + 28
    cw = r.right - cx - 12
    M.texto(screen, "Nadie ofrece nada. Ni una panadería.", (cx, r.y + 28), 34, 'titulo', M.TINTA, 'midleft', cw, 22)
    M.texto(screen, _proxima_ventana_txt(estado), (cx, r.y + 62), 18, 'negrita', FC.SEPIA, 'midleft', cw, FC.minimo(14))

    ref_j = P.valor_referencia(estado, espacio) // n_j
    consejos = (
        f"Sin patrocinador en {P.NOMBRE_ESPACIO[espacio].lower()} pierdes unos {FC.dinero(ref_j)} por jornada.",
        f"Tu reputación comercial ({rep}/100) multiplica las ofertas por ×{mult:.2f}.",
        "Cumple los objetivos de las otras marcas y evita rescindir para atraer mejores contratos.",
    )
    for k, txt in enumerate(consejos):
        cy = r.y + 102 + k * 30
        pygame.draw.rect(screen, M.ROJO if k == 0 else M.TINTA, (cx, cy - 5, 5, 18))
        M.texto(screen, txt, (cx + 14, cy + 4), 16, 'negrita' if k == 0 else 'texto',
                M.ROJO if k == 0 else M.TINTA, 'midleft', cw - 16, FC.minimo(14))


# ════════════════════════════════════════════════════════════ pantalla principal
def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        mi = estado.get('mi_equipo')
        p = P.datos(estado)
        esp_i = max(0, min(int(estado.get('patro_esp', 0) or 0), 2))
        of_i = int(estado.get('patro_of', 0) or 0)
        confirma = estado.get('patro_confirma')
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        ofertas = P.ofertas_de(estado, ESPACIOS[esp_i])
        accion = None

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            pestana = FC.evento_pestana(ev, 'patrocinios')
            if pestana:
                return FC.abrir(estado, pestana)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if rects['volver'].collidepoint(ev.pos):
                    return _salir(estado)
                hecho = False
                for i in range(3):
                    if p['contratos'].get(ESPACIOS[i]) and _rect_rescindir(i).collidepoint(ev.pos):
                        esp_i, accion, hecho = i, ('rescindir', i), True
                    elif _rect_espacio(i).collidepoint(ev.pos) and not hecho:
                        if i != esp_i:
                            of_i = 0
                        esp_i, confirma, hecho = i, None, True
                if not hecho:
                    for k in range(len(ofertas)):
                        ro = _rects_oferta(k)
                        for nombre in ('firmar', 'prima', 'n1', 'n2', 'rechazar'):
                            if ro[nombre].collidepoint(ev.pos):
                                of_i, accion = k, (nombre, k)
                        if accion is None and ro['fila'].collidepoint(ev.pos):
                            of_i = k
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    if confirma is None:
                        return _salir(estado)
                    confirma = None
                    estado.pop('patro_msg', None)
                elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    esp_i, of_i, confirma = (esp_i + (1 if ev.key == pygame.K_RIGHT else -1)) % 3, 0, None
                elif ev.key == pygame.K_UP:
                    of_i -= 1
                elif ev.key == pygame.K_DOWN:
                    of_i += 1
                elif ev.key == pygame.K_x or (ev.key == pygame.K_RETURN and confirma is not None):
                    accion = ('rescindir', esp_i)
                elif ev.key in (pygame.K_f, pygame.K_p, pygame.K_1, pygame.K_2, pygame.K_r):
                    accion = ({pygame.K_f: 'firmar', pygame.K_p: 'prima', pygame.K_1: 'n1', pygame.K_2: 'n2',
                               pygame.K_r: 'rechazar'}[ev.key], of_i)

        espacio = ESPACIOS[esp_i]
        ofertas = P.ofertas_de(estado, espacio)
        of_i = max(0, min(of_i, len(ofertas) - 1)) if ofertas else 0

        if accion is not None:
            tipo, idx = accion
            if tipo == 'rescindir':
                if p['contratos'].get(espacio) is None:
                    confirma = None
                elif confirma == espacio:
                    _ok, estado['patro_msg'] = P.rescindir(estado, espacio)
                    confirma = None
                else:
                    confirma = espacio
                    estado['patro_msg'] = (f"¿Rescindir con {p['contratos'][espacio]['marca']}? Multa de "
                                           f"{FC.dinero(P.multa_rescision(estado, espacio))} y −8 de reputación. "
                                           "Pulsa RESCINDIR otra vez (o Enter) · ESC cancela.")
            elif ofertas and 0 <= idx < len(ofertas):
                o = ofertas[idx]
                confirma = None
                if tipo == 'firmar':
                    _ok, estado['patro_msg'] = P.firmar(estado, o['id'])
                elif tipo == 'prima':
                    _ok, estado['patro_msg'] = P.firmar(estado, o['id'], con_prima=True)
                elif tipo in ('n1', 'n2'):
                    _ok, estado['patro_msg'] = P.negociar(estado, o['id'], 1 if tipo == 'n1' else 2)
                else:
                    P.rechazar(estado, o['id'])
                    estado['patro_msg'] = f"Rechazaste la oferta de {o['marca']}."
            ofertas = P.ofertas_de(estado, espacio)
            of_i = max(0, min(of_i, len(ofertas) - 1)) if ofertas else 0
        estado['patro_esp'], estado['patro_of'], estado['patro_confirma'] = esp_i, of_i, confirma

        # --- dibujo en el mundo de prensa salmón ---
        anual_vis = FC.contar(estado, 'patro_anual', P.ingreso_anual(estado))
        FC.cabecera(screen, estado, 'patrocinios', mouse_pos, "Patrocinios", rects['volver'],
                    f"Fijo anual {FC.dinero(anual_vis)}  ·  Por jornada {FC.dinero(int(P.cobro_jornada(estado) * ciudad.factor(estado, 'patrocinio')))}")

        # Medidor de reputación comercial a la derecha de las pestañas
        rep = int(p.get('reputacion', 50))
        r_rep = rects['reputacion']
        M.texto(screen, f"Reputación comercial {rep}/100", (r_rep.x, r_rep.centery), 17, 'negrita',
                M.ROJO if rep < P.REP_SIN_INTERES else M.TINTA, 'midleft', 250, FC.minimo(14))
        M.barra(screen, (r_rep.right - 184, r_rep.y + 8, 184, 14), rep, 100,
                M.ROJO if rep < P.REP_SIN_INTERES else M.TINTA, FC.CREMA)
        EXP.registrar(r_rep, 'reputacion')

        n = max(1, int(getattr(estado.get('liga'), 'num_jornadas', 22) or 22))
        oferta_sel = ofertas[of_i] if ofertas and 0 <= of_i < len(ofertas) else None
        for i, esp in enumerate(ESPACIOS):
            _dibujar_espacio(screen, estado, mi, i, esp, p['contratos'].get(esp), P.ofertas_de(estado, esp),
                             i == esp_i, confirma, n, mouse_pos, oferta_sel if i == esp_i else None)

        # Franja de mensaje / confirmación entre los anuncios y las ofertas
        msg = estado.get('patro_msg')
        if msg:
            r_msg = pygame.Rect(24, 410, 1232, 22)
            pygame.draw.rect(screen, M.ROJO if confirma is not None else FC.CREMA, r_msg)
            M.texto(screen, msg, (r_msg.x + 12, r_msg.centery), 16, 'negrita',
                    M.PAPEL if confirma is not None else M.TINTA, 'midleft', r_msg.width - 24, FC.minimo(14))

        # Hoja inferior: ofertas para el espacio seleccionado
        FC.hoja_prensa(screen, R_OFERTAS, M.PAPEL)
        M.texto(screen, f"Ofertas para {P.NOMBRE_ESPACIO[espacio].lower()}",
                (R_OFERTAS.x + 16, R_OFERTAS.y + 22), 26, 'titulo', M.TINTA, 'midleft', 500, 20)
        if ofertas:
            M.texto(screen, "F firmar · P con prima al contado · 1 (+10%) · 2 (+20%) · R rechazar",
                    (R_OFERTAS.right - 16, R_OFERTAS.y + 22), 15, 'negrita', FC.SEPIA, 'midright', 580, FC.minimo(14))
        pygame.draw.line(screen, FC.LINEA, (R_OFERTAS.x + 14, R_OFERTAS.y + 38), (R_OFERTAS.right - 14, R_OFERTAS.y + 38), 1)

        if not ofertas:
            _dibujar_vacio_ofertas(screen, estado, mi, espacio, p['contratos'].get(espacio), rep, confirma)
            return None

        for k, o in enumerate(ofertas[:3]):
            ro = _rects_oferta(k)
            fila = ro['fila']
            navegacion.registrar(fila, o['marca'])
            elegida = (k == of_i)
            pygame.draw.rect(screen, FC.CREMA if elegida else (M.PAPEL if k % 2 == 0 else (252, 246, 242)), fila)
            pygame.draw.rect(screen, M.TINTA if elegida else FC.LINEA, fila, 3 if elegida else 1)
            if elegida:
                pygame.draw.rect(screen, M.ROJO, (fila.x, fila.y, 7, fila.height))

            caja_logo = pygame.Rect(fila.x + 14, fila.y + 5, 152, fila.height - 10)
            pygame.draw.rect(screen, M.PAPEL, caja_logo)
            pygame.draw.rect(screen, FC.LINEA, caja_logo, 1)
            s = LOGOS.logo(o['marca'], caja_logo.width - 12, caja_logo.height - 8, 'color')
            screen.blit(s, s.get_rect(center=caja_logo.center))

            x = caja_logo.right + 14
            ancho_t = ro['firmar'].x - x - 14
            titulo = f"{o['marca']} · {o['rubro'].capitalize()} · {PERFIL_TXT.get(o['perfil'], o['perfil'])}"
            if o.get('renovacion'):
                titulo += " · RENOVACIÓN"
            M.texto(screen, titulo, (x, fila.y + 15), 18, 'negrita', M.TINTA, 'midleft', ancho_t, FC.minimo(14))
            M.texto(screen, f"Fijo {FC.dinero(o['fijo'])}/año · Bono {FC.dinero(o['bono'])} · "
                            f"{o['anios']} año{'s' if o['anios'] != 1 else ''} · Prima {FC.dinero(int(o['fijo'] * P.PRIMA_FRAC))}",
                    (x, fila.y + 35), 16, 'negrita', FC.TINTA_SUAVE, 'midleft', ancho_t, FC.minimo(14))
            M.texto(screen, "Objetivo: " + o['objetivo']['texto'], (x, fila.y + 54), 15, 'texto',
                    FC.SEPIA, 'midleft', ancho_t, FC.minimo(14))

            M.boton(screen, ro['firmar'], "FIRMAR", ro['firmar'].collidepoint(mouse_pos),
                    principal=elegida and confirma is None, px=16)
            M.boton(screen, ro['prima'], "PRIMA", ro['prima'].collidepoint(mouse_pos), px=16)
            if not o.get('negociada'):
                M.boton(screen, ro['n1'], "+10%", ro['n1'].collidepoint(mouse_pos), px=16)
                M.boton(screen, ro['n2'], "+20%", ro['n2'].collidepoint(mouse_pos), px=16)
            M.boton(screen, ro['rechazar'], "NO", ro['rechazar'].collidepoint(mouse_pos), px=16)
        return None
    except Exception as e:
        logger.error(f"Error en patrocinios_screen: {e}", exc_info=True)
        return 'league_screen'
