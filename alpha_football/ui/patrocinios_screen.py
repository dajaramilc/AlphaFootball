# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Patrocinios (Pygame)
Con las pestañas de Finanzas (finanzas_comun.py).
v4.9.0: los 3 espacios (camiseta, manga, estadio) con su contrato, objetivo y años; reputación
comercial; y las ofertas del espacio elegido: firmar (con o sin prima), negociar o rechazar.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
from alpha_football.ui import logos_marcas as LOGOS
import logging
from typing import Optional
import pygame

try:
    from alpha_football.ui.theme import (
        SCREEN_W, SCREEN_H, COLORS, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
    )
except Exception:
    SCREEN_W, SCREEN_H = 1280, 720
    COLORS = {'bg': (10, 14, 26), 'verde': (0, 255, 136), 'dorado': (255, 215, 0),
              'rojo': (255, 68, 68), 'azul': (0, 191, 255), 'blanco': (255, 255, 255), 'panel': (20, 26, 46)}
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
    def draw_button(screen, rect, text, hover): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=6); return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

from alpha_football import patrocinios as P
from alpha_football.ui import explicaciones as EXP
from alpha_football.ui import finanzas_comun as FC

logger = logging.getLogger(__name__)

ESPACIOS = [esp for esp, _w in P.ESPACIOS]
R_OFERTAS = pygame.Rect(24, 392, 1232, 304)        # termina en y=696 (barra de atajos)
OFERTA_Y0, OFERTA_H = 432, 87
PERFIL_TXT = {'conservadora': "Conservadora", 'equilibrada': "Equilibrada", 'ambiciosa': "Ambiciosa"}


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER), 'reputacion': pygame.Rect(820, 66, 436, 26)}


def _rect_espacio(i: int) -> pygame.Rect:
    return pygame.Rect(24 + i * 414, 122, 404, 262)


def _rect_rescindir(i: int) -> pygame.Rect:
    r = _rect_espacio(i)
    return pygame.Rect(r.right - 162, r.bottom - 42, 150, 32)


def _rects_oferta(k: int) -> dict:
    y = OFERTA_Y0 + k * OFERTA_H
    return {'fila': pygame.Rect(28, y, R_OFERTAS.width - 8, OFERTA_H - 2),
            'firmar': pygame.Rect(760, y + 22, 104, 40), 'prima': pygame.Rect(872, y + 22, 104, 40),
            'n1': pygame.Rect(984, y + 22, 80, 40), 'n2': pygame.Rect(1072, y + 22, 80, 40),
            'rechazar': pygame.Rect(1160, y + 22, 86, 40)}


def _salir(estado: dict) -> str:
    estado.pop('patro_msg', None)
    estado.pop('patro_confirma', None)
    return 'league_screen'


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        p = P.datos(estado)
        esp_i = max(0, min(int(estado.get('patro_esp', 0) or 0), 2))
        of_i = int(estado.get('patro_of', 0) or 0)
        confirma = estado.get('patro_confirma')
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        ofertas = P.ofertas_de(estado, ESPACIOS[esp_i])
        accion = None                                    # ('firmar'|'prima'|'n1'|'n2'|'rechazar', k) o ('rescindir', i)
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
        of_i = max(0, min(of_i, len(ofertas) - 1))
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
            of_i = max(0, min(of_i, len(ofertas) - 1))
        estado['patro_esp'], estado['patro_of'], estado['patro_confirma'] = esp_i, of_i, confirma

        # --- dibujo ---
        draw_gradient_bg(screen)
        M.cabecera(screen, "Patrocinios", mouse_pos,
                   f"Fijo anual {FC.dinero(P.ingreso_anual(estado))}  ·  Por jornada {FC.dinero(P.cobro_jornada(estado))}",
                   estado.get('mi_equipo'), rects['volver'])
        FC.dibujar_pestanas(screen, 'patrocinios', mouse_pos)
        rep = int(p.get('reputacion', 50))
        r_rep = rects['reputacion']
        M.texto(screen, f"Reputación comercial {rep}/100", (r_rep.x, r_rep.centery), 19, 'negrita', ancla='midleft')
        M.barra(screen, (r_rep.right - 190, r_rep.y + 6, 190, 14), rep, 100, M.ROJO if rep < 15 else M.TINTA)
        EXP.registrar(r_rep, 'reputacion')
        if estado.get('patro_msg'):
            M.texto(screen, estado['patro_msg'], (24, 109), 18, 'negrita', M.ROJO if confirma is not None else M.TINTA,
                    'midleft', 1232, 14)

        n = max(1, int(getattr(estado.get('liga'), 'num_jornadas', 22) or 22))
        for i, esp in enumerate(ESPACIOS):
            r = _rect_espacio(i)
            navegacion.registrar(r, principal=i == esp_i)
            M.vineta(screen, r)
            n_of = len(P.ofertas_de(estado, esp))
            M.titulo_bloque(screen, r, P.NOMBRE_ESPACIO[esp], f"{n_of} oferta{'s' if n_of != 1 else ''}" if n_of else "", 36)
            if i == esp_i:
                pygame.draw.rect(screen, M.ROJO, r, 5)
            x, y, ancho = r.x + 16, r.y + 36, r.width - 32
            c = p['contratos'].get(esp)
            if not c:
                M.vacio(screen, (r.x, y + 4, r.width, r.height - 44), 'balon', "Aquí no paga ni la tienda del barrio.",
                        f"Pierdes {FC.dinero(P.valor_referencia(estado, esp) // n)} por jornada. "
                        + ("Elige una oferta abajo." if n_of else "Las ofertas llegan en las ventanas de pases."))
                continue
            s = LOGOS.logo(c['marca'], ancho, 80, 'color')
            screen.blit(s, s.get_rect(center=(r.centerx, y + 48)))
            M.texto(screen, f"{c['marca']}  ·  {c['rubro'].capitalize()}  ·  {PERFIL_TXT.get(c['perfil'], c['perfil'])}",
                    (x, y + 100), 17, 'texto', M.GRIS, 'midleft', ancho)
            M.texto(screen, f"Fijo {FC.dinero(c['fijo'])}/año  ·  Bono {FC.dinero(c['bono'])}", (x, y + 126), 20, 'negrita',
                    ancla='midleft', ancho=ancho)
            M.texto(screen, c['objetivo']['texto'], (x, y + 154), 17, ancla='midleft', ancho=ancho, minimo=14)
            frac = P.progreso(estado, c)
            M.barra(screen, (x, y + 170, ancho, 12), frac, 1.0, M.TINTA)
            anios = int(c.get('anios', 1))
            M.texto(screen, f"Le queda{'n' if anios != 1 else ''} {anios} año{'s' if anios != 1 else ''}",
                    (x, _rect_rescindir(i).centery), 18, 'negrita', M.ROJO if anios <= 1 else M.TINTA, 'midleft')
            rr = _rect_rescindir(i)
            M.boton(screen, rr, "CONFIRMAR" if confirma == esp else "RESCINDIR",
                    rr.collidepoint(mouse_pos), principal=confirma == esp)

        M.vineta(screen, R_OFERTAS)
        M.titulo_bloque(screen, R_OFERTAS, f"Ofertas para {P.NOMBRE_ESPACIO[espacio].lower()}", "", 36)
        if not ofertas:
            vacio_r = (R_OFERTAS.x, R_OFERTAS.y + 36, R_OFERTAS.width, R_OFERTAS.height - 36)
            if p['contratos'].get(espacio):
                M.vacio(screen, vacio_r, 'balon', "Este espacio ya tiene dueño.", "Rescinde si quieres escuchar a otros.")
            else:
                M.vacio(screen, vacio_r, 'dormido', "Nadie ofrece nada. Ni una panadería.",
                        "Llegan al abrir la ventana de pases de inicio o de invierno.")
        for k, o in enumerate(ofertas[:3]):
            ro = _rects_oferta(k)
            navegacion.registrar(ro['fila'])
            M.franja(screen, ro['fila'], k, encima=k == of_i)
            if k == of_i:
                pygame.draw.rect(screen, M.TINTA, ro['fila'], 3)
                pygame.draw.rect(screen, M.ROJO, (ro['fila'].x, ro['fila'].y, 8, ro['fila'].height))
            caja_logo = pygame.Rect(ro['fila'].x + 16, ro['fila'].y + 6, 170, ro['fila'].height - 12)
            pygame.draw.rect(screen, M.PAPEL, caja_logo)
            pygame.draw.rect(screen, M.TINTA, caja_logo, 1)
            s = LOGOS.logo(o['marca'], caja_logo.width - 14, caja_logo.height - 10, 'color')
            screen.blit(s, s.get_rect(center=caja_logo.center))
            x, y, ancho = caja_logo.right + 16, ro['fila'].y, ro['firmar'].x - caja_logo.right - 28
            titulo = f"{o['marca']}  ·  {o['rubro'].capitalize()}  ·  {PERFIL_TXT.get(o['perfil'], o['perfil'])}"
            M.texto(screen, titulo + ("  ·  RENOVACIÓN" if o.get('renovacion') else ""), (x, y + 18), 21, 'negrita',
                    ancla='midleft', ancho=ancho)
            M.texto(screen, f"Fijo {FC.dinero(o['fijo'])}/año  ·  Bono {FC.dinero(o['bono'])}  ·  {o['anios']} año{'s' if o['anios'] != 1 else ''}"
                            f"  ·  Prima {FC.dinero(int(o['fijo'] * P.PRIMA_FRAC))}", (x, y + 44), 18, ancla='midleft', ancho=ancho)
            M.texto(screen, "Objetivo: " + o['objetivo']['texto'], (x, y + 68), 17, 'texto', M.GRIS, 'midleft', ancho, 14)
            M.boton(screen, ro['firmar'], "FIRMAR", ro['firmar'].collidepoint(mouse_pos),
                    principal=k == of_i and confirma is None)
            M.boton(screen, ro['prima'], "PRIMA", ro['prima'].collidepoint(mouse_pos))
            if not o.get('negociada'):
                M.boton(screen, ro['n1'], "+10%", ro['n1'].collidepoint(mouse_pos))
                M.boton(screen, ro['n2'], "+20%", ro['n2'].collidepoint(mouse_pos))
            M.boton(screen, ro['rechazar'], "NO", ro['rechazar'].collidepoint(mouse_pos))
        return None
    except Exception as e:
        logger.error(f"Error en patrocinios_screen: {e}", exc_info=True)
        return 'league_screen'
