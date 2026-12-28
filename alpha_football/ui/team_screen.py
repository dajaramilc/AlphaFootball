# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de Dirección de Equipo (Pygame)
Permite al usuario gestionar su plantilla, seleccionar la alineación inicial
de 11 titulares para el próximo partido, usar selección automática y validar
la distribución táctica (1 POR, 3+ DEF, 2+ MED, 1+ DEL).
"""

import sys
import os
import random
from alpha_football.ui import rueda
import logging
from functools import lru_cache
from typing import Optional, Any, Dict, List

from alpha_football import capitan as K
from alpha_football import formaciones as F
from alpha_football import duelos as D
from alpha_football import forma as FORMA            # v0.4.26.0
from alpha_football import ordenes as O
from alpha_football import posiciones as PS          # los 15 puestos
from alpha_football.cantera_vida import pot_texto
from alpha_football.energia import texto_lesion      # v0.4.19.0
from alpha_football.vestuario import PERSONALIDAD_TXT

# Configurar logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
logger = logging.getLogger(__name__)

try:
    import pygame
except ImportError as error_pygame:
    logger.critical(f"Error crítico al importar pygame en team_screen: {error_pygame}.")
    raise error_pygame

from alpha_football.ui import direccion_comun as DC, flecha_forma as FF, manga as M, mercado_comun as MC, navegacion, personajes  # noqa: E402
from alpha_football.ui import capitan_ventana as CV, comparar, explicaciones as EXP, ficha_jugador as FJ, ordenes_panel as OP, tacticas_ventana as TV   # noqa: E402

# Posiciones en campo para formacion 4-3-3 (Fracciones relativas)
POSICIONES_CAMPO_433 = [
    (0.50, 0.88),   # POR
    (0.18, 0.68),   # DEF izq
    (0.38, 0.68),   # DEF centro-izq
    (0.62, 0.68),   # DEF centro-der
    (0.82, 0.68),   # DEF der
    (0.22, 0.45),   # MED izq
    (0.50, 0.45),   # MED centro
    (0.78, 0.45),   # MED der
    (0.22, 0.22),   # DEL izq
    (0.50, 0.22),   # DEL centro
    (0.78, 0.22),   # DEL der
]

POS_ORDEN = {"POR": 0, "DEF": 1, "MED": 2, "DEL": 3}
from alpha_football.estilos import ESTILOS_UI as TACTICAS, NOMBRE_ESTILO, DESC_ESTILO  # v3.3.0: los 9 estilos
MENTALIDADES = ["autobus", "defensiva", "normal", "ofensiva", "todo_o_nada"]
NOMBRE_MENTALIDAD = {"autobus": "AUTOBÚS", "defensiva": "DEFENSIVA", "normal": "NORMAL",
                     "ofensiva": "OFENSIVA", "todo_o_nada": "TODO O NADA"}
ANCHO_MENTALIDAD = (70, 86, 72, 78, 96)          # los cinco botones, según su texto

# --- Disposición (v3.9.0: rects expuestos para la ayuda; el dibujo los usa tal cual) ---
_R_CABECERA = pygame.Rect(20, 10, 1240, 42)
_CAMPO = pygame.Rect(20, 62, 794, 632)
_TACTICA = pygame.Rect(826, 62, 434, 206)
_FICHA = pygame.Rect(826, 274, 434, 208)
_BANCO = pygame.Rect(826, 488, 434, 206)
_CARD_W, _CARD_H = 206, 30           # tarjetas de banco/reservas
R_VISOR_VOLVER = pygame.Rect(1048, 11, 200, 32)
R_VISOR_LISTA = pygame.Rect(826, 62, 434, 632)
R_VISOR_CAMPO = _CAMPO
R_TACTICAS = pygame.Rect(742, 11, 122, 32)     # las tres guardadas (no en vivo)
R_ORDENES = pygame.Rect(_TACTICA.x + 14, _TACTICA.bottom - 38, 136, 30)      # órdenes, papeles, marca y balón parado
R_BANCO_TOGGLE = pygame.Rect(_BANCO.right - 144, _BANCO.y + 6, 134, 26)
R_BANCO_PREV = pygame.Rect(R_BANCO_TOGGLE.x - 80, _BANCO.y + 6, 34, 26)
R_BANCO_NEXT = pygame.Rect(R_BANCO_TOGGLE.x - 42, _BANCO.y + 6, 34, 26)
# balón parado: botones al pie de la ficha (atributo del equipo, texto)
R_VER_FICHA, R_COMPARAR, R_COBRA_LIBRES, R_COBRA_CORNERS, R_CAPITAN = (
    pygame.Rect(_FICHA.x + x, _FICHA.bottom - 34, w, 26) for x, w in ((12, 54), (70, 86), (160, 84), (248, 78), (330, 94)))
R_FICHA_CARA = pygame.Rect(_FICHA.x + 10, _FICHA.y + 6, 44, 46)
ACCIONES_FICHA = [('cerrar', "CERRAR (Esc)", pygame.K_v)]
_COBRADORES = (("cobra_libres", R_COBRA_LIBRES, "TIRO LIBRE", "Tiros libres"),
               ("cobra_corners", R_COBRA_CORNERS, "CÓRNERS", "Córners"))
ANCHO_FICHA, ALTO_FICHA = 132, 116    # la ficha de cada titular; más baja si la formación tiene muchas filas
MS_TITILAR = 400                     # el imparable cambia de tinta a rojo
FALLA_PUESTO = {"amarillo": "!", "naranja": "!!", "rojo": "!!!"}     # cuánto rinde de menos fuera de puesto


def rect_tarjeta_banco(n: int) -> pygame.Rect:
    """v3.9.0: tarjeta n (0-9) del banco / reservas, en dos columnas."""
    return pygame.Rect(_BANCO.x + 9 + n % 2 * (_CARD_W + 4), _BANCO.y + 38 + n // 2 * (_CARD_H + 3), _CARD_W, _CARD_H)


def _salir_direccion(estado, es_amistoso, modo_prepartido):
    for k in ('_original_cobradores', '_original_alignment', '_original_convocados', '_original_formacion',
              '_original_estilo', '_original_mentalidad', '_original_subs', '_original_salieron',
              '_original_ordenes', 'team_sel', 'team_res_page', 'team_view', 'team_tacticas', 'team_ordenes',
              'team_foco_ordenes', 'team_ficha', 'capitan_ventana'):
        estado.pop(k, None)
    if es_amistoso:
        estado.pop('team_contexto', None)
    if modo_prepartido:
        estado.pop('team_modo_prepartido', None)


def _rects_cabecera() -> dict:
    """v2.5.0: controles de la táctica (formación, estilo, mentalidad) y botones de la cabecera."""
    x, y = _TACTICA.x + 14, _TACTICA.y + 9
    rc = {
        # v4.7.0: la formación es un dropdown con un "?" de tácticas afines al lado
        'form_box': pygame.Rect(x, y, 168, 44), 'form_ayuda': pygame.Rect(x + 174, y, 34, 44),
        'tact_prev': pygame.Rect(x, y + 50, 34, 32), 'tact_box': pygame.Rect(x + 34, y + 50, 338, 32),
        'tact_next': pygame.Rect(x + 372, y + 50, 34, 32),
        'auto': pygame.Rect(872, 11, 110, 32), 'cancel': pygame.Rect(990, 11, 116, 32), 'ok': pygame.Rect(1114, 11, 134, 32),
    }
    for m, w in zip(MENTALIDADES, ANCHO_MENTALIDAD):
        rc['ment_' + m] = pygame.Rect(x, y + 122, w - 4, 30)
        x += w + 1
    return rc


def _rects_lista_form(n: int) -> list:
    """v4.7.0: opciones del dropdown de formación, debajo de la caja."""
    box = _rects_cabecera()['form_box']
    return [pygame.Rect(box.x, box.bottom + 4 + i * 24, box.width + 34, 24) for i in range(n)]


def _rect_afines(n: int) -> pygame.Rect:
    """v4.7.0: recuadro del "?" con las tácticas afines de la formación."""
    box = _rects_cabecera()['form_box']
    return pygame.Rect(box.x, box.bottom + 4, 406, 84 + n * 26)


# --- Dibujo ═══════════════════════════════════════════════════════════════════

def _dibujar_cabecera(screen, estado, titulo: str, detalle: str, mouse_pos, equipo=None,
                      botones_extra=(), r_volver=None, t_volver: str = "VOLVER",
                      volver_principal: bool = False) -> None:
    """Cabecera de Dirección sobre cancha verde, con escudo, título en verde acento y acciones."""
    DC.cabecera(screen, estado, titulo, mouse_pos, detalle=detalle, r_volver=r_volver,
                botones_extra=botones_extra, t_volver=t_volver, volver_principal=volver_principal,
                equipo=equipo, mostrar_volver=r_volver is not None)


def _dibujar_cancha(screen, r: pygame.Rect) -> None:
    """Cancha verde de Dirección con franjas de césped y marcas de tiza (en caché)."""
    DC.cancha_verde(screen, r)


@lru_cache(maxsize=64)
def lugares(formacion: str) -> tuple:
    """(alto de la ficha, [centro de cada puesto dentro del campo]). Las filas se estiran a todo el alto y la ficha
    mide lo que dejan libre: ninguna tapa a otra."""
    pos = [(_CAMPO.width * x, y) for x, y in F.posiciones(formacion)]
    arriba, abajo = min(y for _x, y in pos), max(y for _x, y in pos)
    alto = ALTO_FICHA
    for _ in range(4):
        margen = alto / 2 + 10
        k = (_CAMPO.height - 2 * margen) / (abajo - arriba)
        ys = [margen + (y - arriba) * k for _x, y in pos]
        libre = min((abs(ys[a] - ys[b]) for a in range(11) for b in range(a) if abs(pos[a][0] - pos[b][0]) < ANCHO_FICHA + 4),
                    default=alto + 6)
        if libre - 6 >= alto:
            break
        alto = int(libre - 6)
    return alto, [(round(x), round(y)) for (x, _y), y in zip(pos, ys)]


def rect_titular(formacion: str, k: int, campo: pygame.Rect = _CAMPO) -> pygame.Rect:
    """La ficha del titular `k` en la pantalla."""
    alto, centros = lugares(formacion)
    r = pygame.Rect(0, 0, ANCHO_FICHA, alto)
    r.center = (campo.x + centros[k][0], campo.y + centros[k][1])
    return r


def _fondo_ficha(tam: tuple, oscuro: bool) -> pygame.Surface:
    """Papel con el corte en diagonal: a la izquierda la media, a la derecha la trama de la cara. El arquero, en tinta."""
    def crear():
        w, h = tam
        s = pygame.Surface(tam)
        s.fill(M.TINTA if oscuro else M.PAPEL)
        M.poligono(s, [(w * .54, 0), (w, 0), (w, h), (w * .28, h)], M.TONO)
        M.trama(s, (0, 0, w, h), [(int(w * .72), 0), (w, 0), (w, h), (int(w * .46), h)], 6, 1.1, (120, 120, 120))
        for x, g, color in ((.54, 5, M.PAPEL if oscuro else M.TINTA), (1.06, 4, M.TINTA), (1.13, 2, M.TINTA)):
            M.poligono(s, [(w * x, 0), (w * x + g, 0), (w * (x - .26) + g, h), (w * (x - .26), h)], color)
        return s.convert() if pygame.display.get_surface() else s
    return M.capa(('ficha_titular', tam, oscuro), crear)


def _dibujar_titular(screen, j, puesto: str, r: pygame.Rect, equipo=None, sel=False, encima=False, aviso=None, baja=None,
                     amarilla=False, energia=None, nota=None, capitan: bool = False) -> None:
    """La ficha del titular: la media, su cara y la placa «Apellido, PUESTO». Roja: seleccionado. Con ! rinde menos ahí."""
    arquero = puesto == 'POR'
    pygame.draw.rect(screen, M.PAPEL, r.inflate(6, 6))
    screen.blit(_fondo_ficha(r.size, arquero), r)
    placa = pygame.Rect(r.x, r.bottom - 23, r.width, 23)
    try:
        from alpha_football.ui.ficha_jugador import _estado_activo
        cara = personajes.busto(j, getattr(equipo, 'nombre', ''), r.height + 4,
                                personajes.salto_guardado(_estado_activo(), j),
                                camiseta=personajes.tela(equipo) if equipo is not None else None)
        antes = screen.get_clip()
        screen.set_clip(pygame.Rect(r.x, r.y, r.width, r.height - 23).clip(antes))
        screen.blit(cara, cara.get_rect(midbottom=(r.x + round(r.width * .67), r.bottom - 4)))
        screen.set_clip(antes)
    except Exception as e:
        logger.error(f"No se pudo dibujar la cara de {getattr(j, 'apellido', '?')}: {e}")
    titila = not baja and FORMA.nivel(j) == 'imparable' and not M.LECTURA['quieto'] and (pygame.time.get_ticks() // MS_TITILAR) % 2 == 0      # v0.4.26.0
    tinta = M.PAPEL if arquero else M.TINTA
    num = M.texto(screen, j.overall, (r.x + 7, r.y + 22), 42, 'titulo',
                  (M.GRIS_CLARO if arquero else M.GRIS) if baja else (M.ROJO if titila else tinta), 'midleft')
    pygame.draw.rect(screen, M.ROJO if sel else (M.GRIS if encima or baja else M.TINTA), placa)
    fn, fp = M.fuente(17, 'negrita'), M.fuente(14, 'negrita')
    sufijo = f", {puesto}"
    apellido = M.recortar(getattr(j, 'apellido', '') or j.nombre, fn, placa.width - 12 - fp.size(sufijo)[0])
    x = r.centerx - (fn.size(apellido)[0] + fp.size(sufijo)[0]) // 2
    d = M.texto(screen, apellido, (x, placa.centery), 17, 'negrita', M.PAPEL, 'midleft')
    M.texto(screen, sufijo, (d.right, placa.centery + 1), 14, 'negrita', M.PAPEL, 'midleft')
    if energia is not None:
        pygame.draw.rect(screen, M.PAPEL, (r.x, placa.y - 7, r.width, 7))
        _barra_energia(screen, r.x + 3, placa.y - 6, r.width - 6, energia)
    if capitan:
        M.letra_c(screen, (r.right - 14, placa.y - 19))
    # lo que hay que saber de él va bajo la media; en las fichas bajas no cabe y va arriba a la derecha
    baja_o_tarjeta = baja or ('amarilla' if amarilla else None)       # amonestado: cuidado con la 2ª
    holgada = placa.y - num.bottom >= 26
    y = num.bottom + 9 if holgada else r.y + 15
    flecha = 0
    if not baja:                                             # la forma, en el blanco de debajo de la media
        abajo = placa.y - (8 if energia is not None else 0)
        FF.poner(screen, j, (r.x + 19, (num.bottom + abajo) // 2) if holgada else (num.right + 15, r.y + 19), 25 if holgada else 22)
        if holgada:
            flecha, y = 30, (num.bottom + abajo) // 2
    if baja_o_tarjeta:
        _icono_baja(screen, baja_o_tarjeta, (r.x + 16 + flecha if holgada else r.right - 14, y))
    if aviso:                                                # fuera de puesto
        corre = 24 if baja_o_tarjeta else 0
        M.etiqueta(screen, FALLA_PUESTO[aviso], (r.x + 6 + flecha + corre, y) if holgada else (r.right - 3 - corre, y), 15, M.ROJO,
                   'midleft' if holgada else 'midright')
    if nota:                                                 # v3.6.0: nota en vivo
        debajo = not holgada and (aviso or baja_o_tarjeta)
        n = pygame.Rect(r.right - 37, r.y + (28 if debajo else 3), 34, 20)
        pygame.draw.rect(screen, M.PAPEL, n)
        pygame.draw.rect(screen, M.TINTA, n, 1)
        M.texto(screen, nota[0], n.center, 15, 'negrita', M.ROJO if nota[1] == 'rojo' else M.TINTA, 'center')
    pygame.draw.rect(screen, M.ROJO if sel else M.TINTA, r, 4 if sel else 3)


def _render_team_view_mode(screen, estado, team_objetivo, f_riv, mejores, jugadores_riv, mouse_pos, click_pos):
    """v0.8.3: el once probable del RIVAL y su plantilla, solo para mirar, con el botón VOLVER A MI ONCE."""
    est = getattr(team_objetivo, 'estilo_dt', '') or 'anchelottismo'
    media_xi = round(sum(getattr(j, 'overall', 0) for j in mejores) / max(1, len(mejores))) if mejores else 0
    _dibujar_cabecera(screen, estado, "Así juega el rival",
                      f"{team_objetivo.nombre} · {f_riv.formacion} · {NOMBRE_ESTILO.get(est, est.capitalize())} · Media {media_xi}",
                      mouse_pos, equipo=team_objetivo, r_volver=R_VISOR_VOLVER, t_volver="VOLVER A MI ONCE")
    ficha_riv = estado.get('team_ficha')
    if ficha_riv is not None and not any(x is ficha_riv for x in jugadores_riv):
        ficha_riv = estado.pop('team_ficha', None) and None
    if ficha_riv is None and click_pos and R_VISOR_VOLVER.collidepoint(click_pos):
        estado['team_equipo_objetivo'] = None
        return "prepartido_screen" if estado.get('match_mode') else "league_screen"

    _dibujar_cancha(screen, R_VISOR_CAMPO)
    detalle = F.puestos_detalle(f_riv.formacion)
    hits_riv = []
    for k, (j, puesto) in enumerate(zip(mejores, detalle)):
        try:
            area = rect_titular(f_riv.formacion, k, R_VISOR_CAMPO)
            hits_riv.append((area, j))
            _dibujar_titular(screen, j, puesto, area, team_objetivo, encima=area.collidepoint(mouse_pos))
        except Exception as e:
            logger.error(f"No se pudo dibujar a {getattr(j, 'apellido', '?')}: {e}")

    r = DC.hoja(screen, R_VISOR_LISTA, M.PAPEL, banda_top=M.TINTA)
    cab_r = pygame.Rect(r.x, r.y + 4, r.width, 40)
    pygame.draw.rect(screen, DC.HOJA_SUAVE, cab_r)
    pygame.draw.line(screen, M.TINTA, (r.x, cab_r.bottom), (r.right, cab_r.bottom), 2)
    M.texto(screen, "Su plantilla", (r.x + 14, cab_r.centery), 28, 'titulo', M.TINTA, 'midleft')
    M.texto(screen, "En negro, titulares · clic abre ficha", (r.right - 12, cab_r.centery), 14, 'negrita', DC.VERDE_TINTA, 'midright', 240, DC.minimo(14))
    titulares = {id(j) for j in mejores}
    orden = list(mejores) + sorted((j for j in jugadores_riv if id(j) not in titulares),
                                   key=lambda j: (POS_ORDEN.get(getattr(j, 'posicion', ''), 9), -getattr(j, 'overall', 0)))
    y0, alto = cab_r.bottom + 4, 24
    for i, j in enumerate(orden[:(r.bottom - 8 - y0) // alto]):
        fila = pygame.Rect(r.x + 8, y0 + i * alto, r.width - 16, alto - 1)
        hits_riv.append((fila, j))
        es_tit = id(j) in titulares
        encima_r = fila.collidepoint(mouse_pos)
        fondo_r = M.TINTA if es_tit else (DC.HOJA_SUAVE if encima_r else (M.PAPEL if i % 2 == 0 else (246, 250, 247)))
        pygame.draw.rect(screen, fondo_r, fila)
        color = M.PAPEL if es_tit else M.TINTA
        segundo = DC.ACENTO if es_tit else DC.VERDE_TINTA
        M.texto(screen, j.overall, (fila.x + 8, fila.centery), 17, 'negrita', color, 'midleft')
        M.texto(screen, PS.puesto_de(j), (fila.x + 42, fila.centery), 14, 'negrita', segundo, 'midleft')
        MC.nombre(screen, j.nombre_completo, (fila.x + 86, fila.centery), 16, 'negrita' if es_tit else 'texto', color, 'midleft', fila.width - 96, DC.minimo(14))

    if ficha_riv is not None:
        teclas_v = [ev.key for ev in pygame.event.get() if ev.type == pygame.KEYDOWN]
        if FJ.accion_ventana(ACCIONES_FICHA, teclas_v, click_pos):
            estado.pop('team_ficha', None)
        else:
            FJ.dibujar_ventana(screen, ficha_riv, ACCIONES_FICHA, mouse_pos, "Jugador rival", None, team_objetivo)
    elif click_pos:
        tocado = next((j for area, j in hits_riv if area.collidepoint(click_pos)), None)
        if tocado is not None:
            estado['team_ficha'] = tocado
    return None


def _dibujar_tactica(screen, mi_equipo, alin, ment: str, mouse_pos) -> None:
    """Formación (lista y «?»), familiaridad, estilo con su descripción y mentalidad."""
    rc = _rects_cabecera()
    DC.hoja(screen, _TACTICA, M.PAPEL, banda_top=DC.ACENTO)
    r = rc['form_box']
    encima = r.collidepoint(mouse_pos)
    navegacion.registrar(r, 'FORMACIÓN')
    pygame.draw.rect(screen, DC.VERDE_OSC if encima else M.TINTA, r)
    M.texto(screen, alin.formacion, (r.x + 12, r.centery + 2), 42, 'titulo', M.PAPEL, 'midleft', r.width - 40, 24)
    M.texto(screen, "▼", (r.right - 18, r.centery), 18, 'negrita', DC.ACENTO, 'center')
    M.boton(screen, rc['form_ayuda'], "?", rc['form_ayuda'].collidepoint(mouse_pos))
    est = mi_equipo.estilo_dt if mi_equipo.estilo_dt in TACTICAS else TACTICAS[0]
    fam = int(float((mi_equipo.tactica_familiaridad or {}).get(mi_equipo.estilo_dt, 0.0)) * 100)
    x, derecha = rc['form_ayuda'].right + 14, _TACTICA.right - 14
    M.texto(screen, "Familiaridad", (x, r.y + 9), 16, 'negrita', DC.VERDE_TINTA, 'midleft', 120, DC.minimo(14))
    M.texto(screen, f"{fam}%", (derecha, r.y + 9), 17, 'negrita', M.TINTA, 'midright')
    afin = est in F.afines(alin.formacion)
    DC.barra_metrica(screen, x, r.y + 20, derecha - x, 8, fam, 100, DC.CESPED if afin else DC.AMBAR, DC.HOJA_SUAVE)
    pygame.draw.rect(screen, DC.LINEA_SUAVE, (x, r.y + 20, derecha - x, 8), 1)
    M.texto(screen, "Encaja con el dibujo" if afin else "No es afín al dibujo", (x, r.y + 39), 14,
            'negrita', DC.VERDE_TINTA if afin else M.ROJO, 'midleft', derecha - x, DC.minimo(14))
    M.boton(screen, rc['tact_prev'], "◀", rc['tact_prev'].collidepoint(mouse_pos))
    M.boton(screen, rc['tact_next'], "▶", rc['tact_next'].collidepoint(mouse_pos))
    pygame.draw.rect(screen, M.TINTA, rc['tact_box'])
    M.texto(screen, NOMBRE_ESTILO[est], (rc['tact_box'].centerx, rc['tact_box'].centery + 1), 26, 'titulo', M.PAPEL, 'center',
            rc['tact_box'].width - 16)
    y = rc['tact_box'].bottom + 2
    for i, linea in enumerate(M.lineas(DESC_ESTILO[est], _TACTICA.width - 30, 15, maximo=2)):
        M.texto(screen, linea, (_TACTICA.x + 15, y + i * 18), 15, 'texto', DC.VERDE_TINTA, minimo=DC.minimo(14))
    for m in MENTALIDADES:
        b = rc['ment_' + m]
        M.boton(screen, b, NOMBRE_MENTALIDAD[m], b.collidepoint(mouse_pos), marcado=m == ment, px=16)
    M.boton(screen, R_ORDENES, "ÓRDENES (P)", R_ORDENES.collidepoint(mouse_pos), px=17)
    M.texto(screen, OP.texto_resumen(mi_equipo, alin), (R_ORDENES.right + 12, R_ORDENES.centery), 15, 'negrita', DC.VERDE_TINTA, 'midleft',
            _TACTICA.right - R_ORDENES.right - 26, DC.minimo(14))


def _dibujar_ficha(screen, estado, mi_equipo, alin, jsel, sel, en_partido: bool, mouse_pos) -> None:
    """Los datos del jugador elegido, o cómo se hacen los cambios y quién cobra el balón parado."""
    from alpha_football.energia import UMBRAL_AMARILLO, UMBRAL_ROJO
    from alpha_football.vestuario import UMBRAL_MORAL_SALIR
    r = DC.hoja(screen, _FICHA, M.PAPEL, banda_top=M.TINTA)
    x = r.x + 14
    if jsel is None:
        once = [mi_equipo.jugadores[i] for i in alin.titulares if 0 <= i < len(mi_equipo.jugadores)]
        media_xi = round(sum(j.overall for j in once) / max(1, len(once))) if once else 0
        bajas_xi = sum(1 for j in once if baja_de(estado, j, en_partido))
        cab_f = pygame.Rect(r.x, r.y + 4, r.width, 42)
        pygame.draw.rect(screen, DC.HOJA_SUAVE, cab_f)
        pygame.draw.line(screen, DC.LINEA_SUAVE, (r.x, cab_f.bottom), (r.right, cab_f.bottom), 1)
        M.texto(screen, "Elige un jugador", (x, cab_f.centery), 26, 'titulo', M.TINTA, 'midleft', 220)
        etq_xi = f"{bajas_xi} baja{'s' if bajas_xi != 1 else ''} en el XI" if bajas_xi else f"Media XI: {media_xi}"
        M.etiqueta(screen, etq_xi, (r.right - 12, cab_f.centery), 14, M.ROJO if bajas_xi else DC.CESPED, 'midright')
        reglas = ("Titular y suplente: cambio (máximo 5 y uno más en la prórroga; el que sale no vuelve). Dos titulares: cambian de puesto."
                  if en_partido else "Toca a uno y luego a otro para intercambiarlos: del campo, del banco o de las reservas.")
        for n, linea in enumerate(M.lineas(reglas, r.width - 28, 16, maximo=2)):
            M.texto(screen, linea, (x, cab_f.bottom + 8 + n * 21), 16, 'texto', DC.VERDE_TINTA, minimo=DC.minimo(14))
        pygame.draw.line(screen, DC.LINEA_SUAVE, (x, r.y + 102), (r.right - 14, r.y + 102), 2)
        M.texto(screen, "La cinta y el balón parado", (x, r.y + 120), 22, 'titulo', M.TINTA, 'midleft')
        cap, lleva = K.de(mi_equipo), K.de(mi_equipo, once)
        if cap is not None:
            d = M.texto(screen, f"Capitán: {cap.apellido}, {K.en_frase(K.rango(cap))}" + ("" if lleva is cap else f". Hoy: {lleva.apellido}"),
                        (x, r.y + 144), 15, 'negrita', M.ROJO if estado.get('mi_equipo') is mi_equipo and K.falta(estado, cap) else M.TINTA,
                        ancla='midleft', ancho=r.width - 28, minimo=DC.minimo(14))
            EXP.registrar(d, 'capitan')
        for n, (attr, _r, _t, nombre_c) in enumerate(_COBRADORES):
            c = D.cobrador(mi_equipo, once, attr)
            a_mano = getattr(mi_equipo, attr, 0) == c.id
            M.texto(screen, f"{nombre_c}: {c.apellido}{'' if a_mano else ' (auto)'}", (x, r.y + 166 + n * 20), 15,
                    'texto', DC.VERDE_TINTA, ancla='midleft', ancho=R_CAPITAN.x - x - 8, minimo=DC.minimo(14))
        _boton_capitan(screen, estado, mi_equipo, None, en_partido, mouse_pos)
        return
    baja = baja_de(estado, jsel, en_partido)
    letrero, color = {'campo': "Titular", 'banco': "Banco", 'reserva': "Reserva"}[sel[0]], DC.CESPED
    if baja == 'roja':
        from alpha_football.sanciones import partidos_sancion, competicion_actual
        n_s = partidos_sancion(jsel)
        letrero, color = (f"Sanción: {n_s} p. {competicion_actual()}" if n_s else "Expulsado"), M.ROJO
    elif getattr(jsel, 'lesion_dias', 0) > 0 or baja == 'lesion':
        letrero, color = (f"Lesión: {texto_lesion(jsel.lesion_dias, corto=True)}" if jsel.lesion_dias else "Lesionado"), M.ROJO

    # Cabecera oscura con miniatura de la cara (clic abre ficha completa) + nombre + puesto/media/forma
    cab_j = pygame.Rect(r.x, r.y, r.width, 56)
    pygame.draw.rect(screen, M.TINTA, cab_j)
    MC.cara(screen, R_FICHA_CARA, estado, jsel, mi_equipo, zoom=1.2)
    pygame.draw.rect(screen, DC.ACENTO if R_FICHA_CARA.collidepoint(mouse_pos) else M.PAPEL, R_FICHA_CARA, 1)
    xj = R_FICHA_CARA.right + 10
    d_etq = M.etiqueta(screen, letrero, (r.right - 10, r.y + 8), 14, color, 'topright', 150)
    MC.nombre(screen, f"{jsel.nombre} {jsel.apellido}", (xj, r.y + 19), 23, 'titulo', M.PAPEL, 'midleft', d_etq.x - xj - 8, 16)
    puestos_txt = '/'.join([PS.puesto_de(jsel)] + PS.secundarios_de(jsel))
    d = M.texto(screen, f"{puestos_txt} · {jsel.overall}", (xj, r.y + 42), 15, 'negrita', DC.ACENTO, 'midleft', 150, DC.minimo(14))
    f = FF.poner(screen, jsel, (d.right + 14, r.y + 42), 20)
    quedan = FORMA.partidos_restantes(jsel)
    col_forma = M.ROJO_CLARO if FORMA.nivel(jsel) in ('pesima', 'mala') else DC.TIZA
    M.texto(screen, FORMA.lo_que_dice(jsel) + (f" ({quedan} p.)" if quedan else ''), (f.right + 4, r.y + 42), 14, 'negrita', col_forma,
            'midleft', r.right - 10 - f.right - 4, DC.minimo(14))
    ancho_puesto = M.fuente(15, 'negrita').size(puestos_txt)[0]
    EXP.registrar((d.x, d.y, ancho_puesto, d.height), 'puesto')
    EXP.registrar((d.x + ancho_puesto, d.y, d.width - ancho_puesto, d.height), 'media')
    EXP.registrar(f, 'forma')

    en_val = int(_energia_de(estado, jsel, en_partido))
    mo_val = int(getattr(jsel, 'moral', 70))
    barras = [
        ("Ataque", jsel.ataque, M.TINTA), ("Defensa", jsel.defensa, M.TINTA),
        ("Físico", jsel.fisico, M.TINTA), ("Técnica", jsel.tecnica, M.TINTA),
        ("Mental", jsel.mental, M.TINTA),
        ("Moral", mo_val, M.ROJO if mo_val < UMBRAL_MORAL_SALIR else (DC.AMBAR if mo_val < 65 else DC.CESPED)),
        ("Resist.", getattr(jsel, 'resistencia', 50), M.TINTA),
        ("Energía", en_val, M.ROJO if en_val < UMBRAL_ROJO else (DC.AMBAR if en_val < UMBRAL_AMARILLO else DC.CESPED)),
    ]
    for n, (nombre, v, col_b) in enumerate(barras):
        bx, by = x + n % 2 * 130, cab_j.bottom + 5 + n // 2 * 22
        M.texto(screen, nombre, (bx, by + 7), 14, 'negrita', M.TINTA, 'midleft', 76, DC.minimo(14))
        M.texto(screen, v, (bx + 118, by + 7), 15, 'negrita', col_b if nombre in ("Moral", "Energía") else M.TINTA, 'midright')
        DC.barra_metrica(screen, bx, by + 16, 118, 5, max(0, min(99, v)), 99, col_b, DC.HOJA_SUAVE)
        if nombre in ("Moral", "Energía"):
            EXP.registrar((bx, by, 118, 22), 'moral' if nombre == "Moral" else 'energia')
    lados = [("Edad", getattr(jsel, 'edad', '?')), ("Techo", pot_texto(jsel)),
             ("Goles", _goles_totales(estado, jsel)), ("Amar.", _amarillas_ficha(jsel))]     # acumuladas en la temporada
    bx = x + 266
    pygame.draw.line(screen, DC.LINEA_SUAVE, (bx - 10, cab_j.bottom + 6), (bx - 10, cab_j.bottom + 94), 1)
    for n, (nombre, v) in enumerate(lados):
        yc = cab_j.bottom + 14 + n * 22
        M.texto(screen, nombre, (bx, yc), 14, 'texto', DC.VERDE_TINTA, 'midleft', 54, DC.minimo(14))
        M.texto(screen, v, (r.right - 12, yc), 14, 'negrita', M.TINTA, 'midright', 100, DC.minimo(14))
        if nombre == "Techo":
            EXP.registrar((bx, yc - 10, r.right - 12 - bx, 20), 'potencial')
    M.texto(screen, f"Rasgo: {getattr(jsel, 'rasgo', '') or 'ninguno'} · "
                    f"Carácter: {PERSONALIDAD_TXT.get(getattr(jsel, 'personalidad', ''), 'normal')}", (x, r.bottom - 46), 14,
            'texto', DC.VERDE_TINTA, 'midleft', r.width - 28, DC.minimo(14))
    EXP.registrar((x, r.bottom - 56, r.width - 28, 20), 'rasgo')
    for b, texto in ((R_VER_FICHA, "FICHA"), (R_COMPARAR, "COMPARAR")):
        M.boton(screen, b, texto, b.collidepoint(mouse_pos), px=15)
    if jsel.posicion != 'POR':      # quién cobra: otro clic en el marcado vuelve a automático
        for attr, b, texto, _n in _COBRADORES:
            suyo = getattr(mi_equipo, attr, 0) == jsel.id
            M.boton(screen, b, "", b.collidepoint(mouse_pos), marcado=suyo, registrar=False)
            navegacion.registrar(b, texto)
            M.texto(screen, f"{'✓ ' if suyo else ''}{'T. LIBRES' if attr == 'cobra_libres' else 'CÓRNERS'}", b.center, 14,
                    'negrita', M.PAPEL if suyo or b.collidepoint(mouse_pos) else M.TINTA, 'center', b.width - 6, DC.minimo(14))
    _boton_capitan(screen, estado, mi_equipo, jsel, en_partido, mouse_pos)


def _elige_capitan(estado, mi_equipo, en_partido: bool) -> bool:
    """La cinta se da en tu club de la carrera y con el balón quieto."""
    return not en_partido and mi_equipo is estado.get('mi_equipo') and not estado.get('torneo_libre') and not estado.get('reto_partido')


def _boton_capitan(screen, estado, mi_equipo, jsel, en_partido: bool, mouse_pos) -> None:
    if _elige_capitan(estado, mi_equipo, en_partido):
        M.boton(screen, R_CAPITAN, "CAPITÁN (C)", R_CAPITAN.collidepoint(mouse_pos), marcado=jsel is not None and K.elegido(mi_equipo) is jsel, px=15)
        EXP.registrar(R_CAPITAN, 'capitan')


def _flash(estado, msg, seg=2.0):
    estado['team_flash_msg'] = msg
    estado['team_flash_timer'] = seg
    estado['team_flash_hasta'] = pygame.time.get_ticks() + int(seg * 1000)


def _jugador_de(alin, jugadores, sel):
    """Jugador (objeto) de una selección (zona, i) o None si es inválida."""
    try:
        zona, i = sel
        idx = alin.titulares[i] if zona == 'campo' else alin.convocados[i] if zona == 'banco' else i
        return jugadores[idx] if 0 <= idx < len(jugadores) else None
    except Exception:
        return None


def _energia_de(estado, j, en_partido: bool) -> float:
    """v3.1.0: energía a mostrar (en vivo = la del minuto actual según lo que lleva jugado)."""
    from alpha_football import energia as E
    if en_partido:
        ctx, mi = estado.get('sim_ctx'), estado.get('mi_equipo')
        if ctx is not None and mi is not None:
            from alpha_football.engine import energia_viva
            lado = next((l for l, i in ctx.ids_equipo.items() if i == mi.id), 'l')
            return energia_viva(ctx, lado, mi, j, int(estado.get('sim_minuto', 0) or 0))
        # v3.3.0: mismo multiplicador de gasto que el motor (Kloppismo gasta más).
        from alpha_football.estilos import factor_gasto_estilo
        mult = factor_gasto_estilo(getattr(estado.get('mi_equipo'), 'estilo_dt', ''))
        return E.energia_en_minuto(j, (estado.get('sim_minuto_por_jugador') or {}).get(j.id, 0), mult)
    return float(getattr(j, 'energia', 100.0))


def texto_nota_vivo(j, estado):
    """v3.6.0: nota en vivo del titular (fuente: estado['sim_nota_por_jugador'] de match_screen,
    que arranca en 6.0) como (texto, color): ≥ 7.5 verde, ≥ 6 blanco, < 6 rojo. None sin partido."""
    try:
        notas = (estado or {}).get('sim_nota_por_jugador')
        if not isinstance(notas, dict):
            return None
        n = float(notas.get(getattr(j, 'id', None), 6.0) or 6.0)
        return (f"{n:.1f}", 'verde' if n >= 7.5 else ('blanco' if n >= 6 else 'rojo'))
    except Exception as e:
        logger.error(f"No se pudo leer la nota en vivo: {e}")
        return None


def baja_de(estado, j, en_partido: bool) -> Optional[str]:
    """'roja' / 'lesion' si el jugador no está disponible (en vivo: expulsado o lesionado en este
    partido; fuera del partido: sancionado o lesionado); None si puede jugar."""
    try:
        if en_partido:
            ctx = estado.get('sim_ctx')
            if ctx is None or id(j) not in ctx.fuera:
                return None
            tipo = next((i.get('tipo') for i in ctx.incidencias if i.get('jugador_id') == id(j)), None)
            return 'roja' if tipo == 'sancion' else 'lesion'
        from alpha_football.sanciones import sancionado
        if sancionado(j):                 # la sanción de la competición del próximo partido
            return 'roja'
        if getattr(j, 'lesion_dias', 0) > 0:
            return 'lesion'
    except Exception as e:
        logger.error(f"No se pudo saber si {getattr(j, 'apellido', '?')} está disponible: {e}")
    return None


def _goles_totales(estado: dict, j) -> int:
    """v0.4.11.0: goles de todas las competiciones para la tarjeta del jugador."""
    try:
        from alpha_football.competiciones import goles_totales
        return goles_totales(estado, j, getattr(estado.get('mi_equipo'), 'nombre', None))
    except Exception as e:
        logger.error(f"No se pudieron sumar los goles de copa: {e}")
        return int(getattr(j, 'goles', 0) or 0)


def _amarillas_ficha(j) -> str:
    from alpha_football.sanciones import amarillas, limite
    return f"L {amarillas(j, 'liga')}/{limite('liga')} · C {amarillas(j, 'copa')}/{limite('copa')}"


def amarillas_de(estado, j, en_partido: bool) -> int:
    """Amarillas que lleva el jugador en el partido en vivo (0 fuera del partido)."""
    if not en_partido:
        return 0
    ctx = estado.get('sim_ctx')
    return int(getattr(ctx, 'amarillas', {}).get(id(j), 0) or 0) if ctx is not None else 0


def _icono_baja(screen, tipo: str, centro: tuple) -> None:
    """Tarjeta o cruz de lesión (mismos íconos que el post-partido)."""
    try:
        from alpha_football.ui.postpartido import dibujar_icono
        dibujar_icono(screen, tipo, centro)
    except Exception as e:
        logger.error(f"No se pudo dibujar el ícono de baja: {e}")


def _barra_energia(screen, x, y, ancho, e, alto: int = 5) -> None:
    """Negra si está bien, gris si ya rinde menos y roja si está fundido."""
    from alpha_football.energia import UMBRAL_AMARILLO, UMBRAL_ROJO   # v4.4.0
    M.barra(screen, (x, y, ancho, alto), max(0.0, min(100.0, e)), 100,
            M.TINTA if e >= UMBRAL_AMARILLO else (M.GRIS if e >= UMBRAL_ROJO else M.ROJO))


def _dibujar_tarjeta(screen, rect, j, seleccionada, hover, sustituido=False, energia=None, baja=None,
                     amarilla=False, capitan=False):
    """Un suplente o reserva: media, apellido, puesto y moral (o por qué no puede jugar) y energía."""
    fuera = bool(baja) or sustituido or getattr(j, 'lesion_dias', 0) > 0
    fondo = M.ROJO if seleccionada else (DC.HOJA_SUAVE if hover else (M.TONO if fuera else M.PAPEL))
    color = M.PAPEL if seleccionada else M.TINTA
    pygame.draw.rect(screen, fondo, rect)
    M.texto(screen, j.overall, (rect.x + 20, rect.centery - 2), 25, 'titulo', color if not fuera or seleccionada else M.GRIS, 'center')
    pygame.draw.line(screen, DC.LINEA_SUAVE if not seleccionada else M.PAPEL, (rect.x + 39, rect.y), (rect.x + 39, rect.bottom - 1), 2)
    flecha = 0 if baja or getattr(j, 'lesion_dias', 0) > 0 else 24
    x, ancho = rect.x + 46, rect.width - 46 - (26 if baja or amarilla else 6) - (20 if capitan else 0) - flecha
    M.texto(screen, getattr(j, 'apellido', '') or j.nombre, (x, rect.y + 8), 15, 'negrita', color, 'midleft', ancho, DC.minimo(14))
    if baja == 'roja':
        from alpha_football.sanciones import partidos_sancion as _ps
        n_s = _ps(j)
        aviso = f"Sanc. {n_s}p" if n_s else "Exp."
    elif sustituido:
        aviso = "Ya salió"
    elif getattr(j, 'lesion_dias', 0) > 0:
        aviso = f"Les. {texto_lesion(j.lesion_dias, corto=True)}"
    else:
        aviso = ''
    sub_txt = f"{PS.puesto_de(j)} · {aviso}" if aviso else f"{PS.puesto_de(j)} · M{getattr(j, 'moral', 70)}"
    M.texto(screen, sub_txt, (x, rect.y + 22), 14, 'negrita' if aviso else 'texto',
            M.ROJO if aviso and not seleccionada else (M.PAPEL if seleccionada else DC.VERDE_TINTA), 'midleft', ancho, DC.minimo(14))
    _barra_energia(screen, rect.x + 4, rect.bottom - 6, 32,
                   float(getattr(j, 'energia', 100.0)) if energia is None else energia, 4)   # v3.1.0
    if baja or amarilla:
        _icono_baja(screen, baja or 'amarilla', (rect.right - 14, rect.y + 13))
    if capitan:
        M.letra_c(screen, (rect.right - (36 if baja or amarilla else 13) - flecha, rect.y + 12))
    if flecha:
        FF.poner(screen, j, (rect.right - (38 if amarilla else 14), rect.centery - 1), 19)


SUBS_MAX_PARTIDO = 5        # uno más en la prórroga


def _tope_cambios(estado) -> int:
    return getattr(estado.get('sim_ctx'), 'tope_cambios', SUBS_MAX_PARTIDO)


def _cambio_en_partido(estado, alin, jugadores, sel, hit, subs_hechas, salieron):
    """v2.3.6: aplica un intercambio EN VIVO respetando las reglas del partido.
    campo↔campo = cambio de puesto (gratis); campo↔banco = sustitución (cuenta,
    máx. 5, el que sale no puede volver a entrar); banco↔banco no aplica."""
    zonas = {sel[0], hit[0]}
    if zonas == {'campo'}:
        F.intercambiar(alin, sel, hit)
        _flash(estado, "Cambio de puesto", 1.2)
        return
    if zonas != {'campo', 'banco'}:
        _flash(estado, "Elige un titular y un suplente del banco", 1.8)
        return
    campo = sel if sel[0] == 'campo' else hit
    banco = hit if campo is sel else sel
    idx_sale = alin.titulares[campo[1]]
    idx_entra = alin.convocados[banco[1]]
    # v4.1.0: un expulsado (o lesionado sin cambio) ya no está en la cancha: no se reemplaza
    if id(jugadores[idx_sale]) in getattr(estado.get('sim_ctx'), 'fuera', set()):
        _flash(estado, f"{jugadores[idx_sale].apellido} ya no está en la cancha", 2.2)
        return
    if idx_entra in salieron:
        _flash(estado, f"{jugadores[idx_entra].apellido} ya fue sustituido: no puede volver", 2.2)
        return
    tope = _tope_cambios(estado)
    if subs_hechas >= tope:
        _flash(estado, f"Ya hiciste los {tope} cambios permitidos", 2.2)
        return
    if getattr(jugadores[idx_entra], 'lesion_dias', 0) > 0:
        _flash(estado, f"{jugadores[idx_entra].apellido} está lesionado", 2.0)
        return
    F.intercambiar(alin, campo, banco)
    salieron.add(idx_sale)
    estado['sim_salieron'] = sorted(salieron)
    estado['sim_subs_realizadas'] = subs_hechas + 1
    sale, entra = jugadores[idx_sale].apellido, jugadores[idx_entra].apellido
    estado.setdefault('sim_comentarios', []).append(
        f"CAMBIO ({subs_hechas + 1}/{tope}): SALE {sale}, ENTRA {entra}")
    _flash(estado, f"Sale {sale} · entra {entra}", 1.6)


def _igual_que_al_abrir(estado: dict, equipo, alin, subs: int) -> bool:
    """¿La dirección en vivo sigue como cuando se abrió?"""
    ahora = {'alignment': list(alin.titulares), 'convocados': list(alin.convocados), 'formacion': alin.formacion, 'estilo': equipo.estilo_dt,
             'mentalidad': getattr(equipo, 'mentalidad', 'normal'), 'subs': int(subs or 0),
             'cobradores': (equipo.cobra_libres, equipo.cobra_corners)}
    return all(estado.get('_original_' + k, v) == v for k, v in ahora.items()) and \
        O.limpias(estado.get('_original_ordenes')) == O.limpias(equipo.ordenes)


def _render_direccion(screen, estado, mi_equipo, alin, es_amistoso, modo_prepartido,
                      ret_screen, mouse_pos, click_pos, en_partido=False, key_events=None):
    """
    v2.3.5: Dirección de equipo estilo FIFA. Una sola pantalla: los 11 en el campo,
    y a la derecha la táctica, la ficha del jugador seleccionado y el banco (10).
    Clic en un jugador = seleccionarlo; clic en otro = intercambiarlos
    (campo↔campo cambia de puesto, campo/banco↔banco/reserva cambia de jugador).
    Nunca se borra a nadie: siempre hay 11 titulares.

    en_partido=True (dirección EN VIVO desde match_screen): sin reservas (solo entran
    los convocados), máximo 5 cambios, el que sale no vuelve y sin AUTO. REANUDAR
    devuelve `ret_screen`; DESHACER revierte lo hecho desde que se abrió. Todo vale solo
    para ese partido (match_screen restaura la alineación al terminar).
    """
    if estado.get('current_screen') == 'match_screen':
        navegacion.modal()     # táctica en vivo: tapa el partido
    jugadores = mi_equipo.jugadores
    subs_hechas = int(estado.get('sim_subs_realizadas', 0) or 0)
    salieron = set(estado.get('sim_salieron', []) or [])
    form_lista = F.lista_formaciones()
    if key_events is None:   # v4.2.0: en vivo, match_screen ya leyó los eventos y los pasa
        key_events = [e for e in pygame.event.get() if e.type == pygame.KEYDOWN]
    sel = estado.get('team_sel')
    if sel is not None and _jugador_de(alin, jugadores, sel) is None:
        sel = estado['team_sel'] = None
    ver_reservas = estado.get('team_view') == 'reservas' and not en_partido
    if '_original_ordenes' not in estado:       # para CANCELAR y DESHACER (en vivo la foto de match_screen no las trae)
        estado['_original_ordenes'] = O.limpias(getattr(mi_equipo, 'ordenes', None))
    if estado.get('team_ordenes') is not None:
        OP.render(screen, estado, mi_equipo, alin, en_partido, key_events, click_pos, mouse_pos)
        return None
    if estado.pop('team_foco_ordenes', None):
        navegacion.enfocar(R_ORDENES)

    # --- Cabecera: título, cicladores y acciones ---
    rc = _rects_cabecera()
    r_f_box, r_f_ayuda = rc['form_box'], rc['form_ayuda']
    # v4.7.0: con el dropdown o el "?" abiertos, teclas y clics van solo a ellos
    form_abierto, afines_abierto = bool(estado.get('team_form_abierto')), bool(estado.get('team_afines_abierto'))
    popup_keys, popup_click = [], None
    con_tacticas = not en_partido and not es_amistoso
    ventana_tac = con_tacticas and estado.get('team_tacticas') is not None
    ficha = estado.get('team_ficha')          # la ficha completa, encima de todo
    if ficha is not None and not any(x is ficha for x in jugadores):
        ficha = estado.pop('team_ficha') and None
    con_capitan = _elige_capitan(estado, mi_equipo, en_partido)
    ventana_cap = con_capitan and estado.get('capitan_ventana') is not None
    if form_abierto or afines_abierto or ventana_tac or ventana_cap or ficha is not None:
        popup_keys, key_events = key_events, []
        popup_click, click_pos = click_pos, None
    r_t_prev, r_t_next = rc['tact_prev'], rc['tact_next']
    b_auto, b_ok, b_cancel = rc['auto'], rc['ok'], rc['cancel']
    ment = getattr(mi_equipo, 'mentalidad', 'normal')
    ment = ment if ment in MENTALIDADES else 'normal'

    once_act = [jugadores[i] for i in alin.titulares if 0 <= i < len(jugadores)]
    media_once = round(sum(j.overall for j in once_act) / max(1, len(once_act))) if once_act else 0
    det_cab = (f"{mi_equipo.nombre} · Cambios {subs_hechas}/{_tope_cambios(estado)}" if en_partido
               else f"{mi_equipo.nombre} · Media XI {media_once}")
    extras_cab = []
    if not en_partido:
        extras_cab.append((b_auto, "AUTO", 17, False))
    if con_tacticas:
        extras_cab.append((R_TACTICAS, "TÁCTICAS (T)", 17, False))
    extras_cab.append((b_cancel, "DESHACER" if en_partido else "CANCELAR", 17, False))
    _dibujar_cabecera(screen, estado, "Dirección en vivo" if en_partido else "Dirección de equipo",
                      det_cab, mouse_pos, equipo=mi_equipo, botones_extra=extras_cab,
                      r_volver=b_ok, t_volver="REANUDAR" if en_partido else "CONFIRMAR", volver_principal=True)
    if b_ok.collidepoint(mouse_pos):
        pygame.draw.rect(screen, M.PAPEL, b_ok, 2)

    # --- Campo con los 11 (slot k = titulares[k]) ---
    _dibujar_cancha(screen, _CAMPO)
    detalle = F.puestos_detalle(alin.formacion)
    hits = []   # (rect, seleccion)
    cap = K.de(mi_equipo)
    for k in range(len(detalle)):
        if k >= len(alin.titulares) or not (0 <= alin.titulares[k] < len(jugadores)):
            continue
        j = jugadores[alin.titulares[k]]
        area = rect_titular(alin.formacion, k)
        hits.append((area, ('campo', k)))
        # fuera de puesto: !, !! o !!!; expulsado / lesionado: ya no lo tenemos
        _dibujar_titular(screen, j, detalle[k], area, mi_equipo, sel == ('campo', k), area.collidepoint(mouse_pos),
                         PS.color(PS.rendimiento(j, detalle[k])), baja_de(estado, j, en_partido),
                         bool(amarillas_de(estado, j, en_partido)), _energia_de(estado, j, en_partido),
                         texto_nota_vivo(j, estado) if en_partido else None, j is cap)

    _dibujar_tactica(screen, mi_equipo, alin, ment, mouse_pos)

    # --- Ficha del jugador seleccionado ---
    jsel = _jugador_de(alin, jugadores, sel) if sel else None
    try:
        _dibujar_ficha(screen, estado, mi_equipo, alin, jsel, sel, en_partido, mouse_pos)
    except Exception as e_ficha:
        logger.error(f"Error al dibujar la ficha: {e_ficha}")

    # --- Banco (10) o reservas abajo ---
    en_listas = set(alin.titulares) | set(alin.convocados)
    reservas = sorted((i for i in range(len(jugadores)) if i not in en_listas),
                      key=lambda i: (POS_ORDEN.get(jugadores[i].posicion, 9), -jugadores[i].overall))
    pag = int(estado.get('team_res_page', 0))
    n_pag = max(1, (len(reservas) + 9) // 10)
    pag = max(0, min(pag, n_pag - 1))
    estado['team_res_page'] = pag

    b_toggle, b_prev, b_next = R_BANCO_TOGGLE, R_BANCO_PREV, R_BANCO_NEXT
    DC.hoja(screen, _BANCO, DC.VERDE_OSC, banda_top=DC.ACENTO)
    titulo = f"Reservas: {len(reservas)}" if ver_reservas else f"Banco: {len(alin.convocados)} de 10"
    if sel is not None and sel[0] == 'reserva' and not ver_reservas:
        titulo = "¿A quién reemplaza?"
    M.texto(screen, titulo, (_BANCO.x + 12, _BANCO.y + 21), 26, 'titulo', M.PAPEL, 'midleft', 200)
    if not en_partido:
        M.boton(screen, b_toggle, "VER BANCO" if ver_reservas else "VER RESERVAS", b_toggle.collidepoint(mouse_pos), px=17)
    if ver_reservas and n_pag > 1:
        M.boton(screen, b_prev, "◀", b_prev.collidepoint(mouse_pos))
        M.boton(screen, b_next, "▶", b_next.collidepoint(mouse_pos))
        M.texto(screen, f"{pag + 1}/{n_pag}", (b_prev.x - 8, b_prev.centery), 17, color=M.PAPEL, ancla='midright')

    if ver_reservas:     # la rueda sobre las reservas pasa de tanda
        rueda.zona(_BANCO, pag, 1, n_pag, lambda n: estado.__setitem__('team_res_page', n), paso=1)

    fila = ([('reserva', i) for i in reservas[pag * 10:pag * 10 + 10]] if ver_reservas
            else [('banco', i) for i in range(len(alin.convocados))])
    for n, s_ in enumerate(fila):
        rect = rect_tarjeta_banco(n)
        j = _jugador_de(alin, jugadores, s_)
        if j is None:
            continue
        hits.append((rect, s_))
        fuera_partido = en_partido and s_[0] == 'banco' and alin.convocados[s_[1]] in salieron
        _dibujar_tarjeta(screen, rect, j, sel == s_, rect.collidepoint(mouse_pos), fuera_partido,
                         _energia_de(estado, j, en_partido), baja=baja_de(estado, j, en_partido),
                         amarilla=bool(amarillas_de(estado, j, en_partido)), capitan=j is cap)
    if ver_reservas and not reservas:
        for n, linea in enumerate(("Aquí no hay nadie.", "Toda la plantilla está en el once o en el banco.")):
            M.texto(screen, linea, (_BANCO.centerx, _BANCO.centery + n * 24), 18, color=M.PAPEL, ancla='center')

    # Mensaje flash
    if pygame.time.get_ticks() < estado.get('team_flash_hasta', 0) and estado.get('team_flash_msg'):
        M.aviso(screen, estado['team_flash_msg'], (_CAMPO.centerx, _CAMPO.y + 34))

    # v4.2.0: cursor de teclado sobre las tarjetas (← → mueve, ↑ ↓ cambia campo/banco,
    # Espacio = clic en la tarjeta: seleccionar / intercambiar)
    if hits:
        for r_h, _s in hits:
            navegacion.registrar(r_h)
        cur = max(0, min(int(estado.get('team_cursor', 0) or 0), len(hits) - 1))
        for ev in key_events:
            if ev.key == pygame.K_RIGHT:
                cur = (cur + 1) % len(hits)
            elif ev.key == pygame.K_LEFT:
                cur = (cur - 1) % len(hits)
            elif ev.key == pygame.K_DOWN:
                cur = next((i for i, (_r, s_) in enumerate(hits) if s_[0] != 'campo'), cur)
            elif ev.key == pygame.K_UP:
                cur = next((i for i, (_r, s_) in enumerate(hits) if s_[0] == 'campo'), cur)
            elif ev.key == pygame.K_SPACE and click_pos is None:
                click_pos = hits[cur][0].center
        estado['team_cursor'] = cur
        if not navegacion.activa(estado):
            pygame.draw.rect(screen, M.ROJO, hits[cur][0].inflate(6, 6), width=3)

    # --- v4.7.0: dropdown de formación y "?" de afines (encima de todo) ---
    accion = None
    if form_abierto:
        rs = _rects_lista_form(len(form_lista))
        navegacion.propio()
        cur_f = int(estado.get('team_form_cursor', form_lista.index(alin.formacion)
                                if alin.formacion in form_lista else 0)) % len(form_lista)
        for ev in popup_keys:
            if ev.key in (pygame.K_DOWN, pygame.K_UP):
                cur_f = (cur_f + (1 if ev.key == pygame.K_DOWN else -1)) % len(form_lista)
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                accion = ('form_set', form_lista[cur_f])
            elif ev.key == pygame.K_ESCAPE:
                estado['team_form_abierto'] = False
        if popup_click:
            hit = next((i for i, r in enumerate(rs) if r.collidepoint(popup_click)), None)
            if hit is not None:
                accion = ('form_set', form_lista[hit])
            else:
                estado['team_form_abierto'] = False
        estado['team_form_cursor'] = cur_f
        if accion or not estado.get('team_form_abierto'):
            estado['team_form_abierto'] = False
            estado.pop('team_form_cursor', None)
        else:
            M.vineta(screen, rs[0].union(rs[-1]).inflate(8, 8))
            for i, (nombre_f, r) in enumerate(zip(form_lista, rs)):
                color, segundo = M.fila(screen, r, i == cur_f, r.collidepoint(mouse_pos))
                actual = nombre_f == alin.formacion
                M.texto(screen, nombre_f, (r.x + 8, r.centery), 18, 'negrita' if actual else 'texto', color, 'midleft')
                nota_f = "la tuya" if actual else ("afín a tu estilo" if mi_equipo.estilo_dt in F.afines(nombre_f) else "")
                M.texto(screen, nota_f, (r.right - 8, r.centery), 15, color=segundo, ancla='midright')
    elif afines_abierto:
        navegacion.propio()
        if popup_click or any(ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE) for ev in popup_keys):
            estado['team_afines_abierto'] = False
        else:
            af = F.afines(alin.formacion)
            r = _rect_afines(len(af))
            M.vineta(screen, r)
            M.texto(screen, f"Tácticas afines a {alin.formacion}", (r.x + 14, r.y + 24), 28, 'titulo', ancla='midleft')
            for i, t in enumerate(af):
                tuya = t == mi_equipo.estilo_dt
                M.texto(screen, f"{NOMBRE_ESTILO.get(t, t)}{' (la tuya)' if tuya else ''}", (r.x + 14, r.y + 56 + i * 26), 19,
                        'negrita' if tuya else 'texto', ancla='midleft')
            M.texto(screen, "Con una afín rindes un poco más. Clic o ESC cierra.", (r.x + 14, r.bottom - 18), 16, color=M.GRIS,
                    ancla='midleft')

    # --- Teclado ---
    for ev in key_events:
        if ev.key == pygame.K_ESCAPE:
            accion = 'soltar' if sel is not None else 'cancelar'
        elif ev.key == pygame.K_RETURN:
            accion = 'confirmar'
        elif ev.key == pygame.K_a and not en_partido:
            accion = 'auto'
        elif ev.key == pygame.K_r and not en_partido:
            accion = 'toggle'
        elif ev.key == pygame.K_t and con_tacticas:
            accion = 'tacticas'
        elif ev.key == pygame.K_c and con_capitan:
            accion = 'capitan'
        elif ev.key == pygame.K_p:
            accion = 'ordenes'
        elif ev.key in (pygame.K_v, pygame.K_x):
            accion = 'ficha' if ev.key == pygame.K_v else 'comparar'
        elif ev.key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
            accion = ('form', -1 if ev.key == pygame.K_LEFTBRACKET else 1)
        elif ev.key in (pygame.K_MINUS, pygame.K_EQUALS):
            accion = ('tact', -1 if ev.key == pygame.K_MINUS else 1)
        elif ev.key in (pygame.K_COMMA, pygame.K_PERIOD):
            accion = ('ment', -1 if ev.key == pygame.K_COMMA else 1)

    # --- Clics ---
    if click_pos and accion is None:
        if r_f_box.collidepoint(click_pos):          # v4.7.0: abre el dropdown
            estado['team_form_abierto'] = True
        elif con_tacticas and R_TACTICAS.collidepoint(click_pos):
            accion = 'tacticas'
        elif R_ORDENES.collidepoint(click_pos):
            accion = 'ordenes'
        elif r_f_ayuda.collidepoint(click_pos):
            estado['team_afines_abierto'] = True
        elif r_t_prev.collidepoint(click_pos) or r_t_next.collidepoint(click_pos):
            accion = ('tact', -1 if r_t_prev.collidepoint(click_pos) else 1)
        elif any(rc['ment_' + m].collidepoint(click_pos) for m in MENTALIDADES):
            mi_equipo.mentalidad = next(m for m in MENTALIDADES if rc['ment_' + m].collidepoint(click_pos))
        elif b_auto.collidepoint(click_pos) and not en_partido:
            accion = 'auto'
        elif jsel is not None and (R_VER_FICHA.collidepoint(click_pos) or R_FICHA_CARA.collidepoint(click_pos)):
            accion = 'ficha'
        elif jsel is not None and R_COMPARAR.collidepoint(click_pos):
            accion = 'comparar'
        elif con_capitan and R_CAPITAN.collidepoint(click_pos):
            accion = 'capitan'
        elif jsel is not None and jsel.posicion != 'POR' and any(c[1].collidepoint(click_pos) for c in _COBRADORES):
            attr, _r, _t, nombre_c = next(c for c in _COBRADORES if c[1].collidepoint(click_pos))
            nuevo = 0 if getattr(mi_equipo, attr, 0) == jsel.id else jsel.id
            setattr(mi_equipo, attr, nuevo)
            _flash(estado, f"{nombre_c}: {jsel.apellido}" if nuevo else f"{nombre_c}: el de mejor técnica", 1.5)
        elif b_ok.collidepoint(click_pos):
            accion = 'confirmar'
        elif b_cancel.collidepoint(click_pos):
            accion = 'cancelar'
        elif b_toggle.collidepoint(click_pos) and not en_partido:
            accion = 'toggle'
        elif ver_reservas and b_prev.collidepoint(click_pos):
            estado['team_res_page'] = (pag - 1) % n_pag
        elif ver_reservas and b_next.collidepoint(click_pos):
            estado['team_res_page'] = (pag + 1) % n_pag
        else:
            hit = next((s_ for r, s_ in hits if r.collidepoint(click_pos)), None)
            if hit is None:
                pass
            elif sel is None:
                estado['team_sel'] = hit
            elif hit == sel:
                estado['team_sel'] = None
            elif sel[0] == 'reserva' and hit[0] == 'reserva':
                estado['team_sel'] = hit          # cambiar de reserva seleccionada
            elif en_partido:
                _cambio_en_partido(estado, alin, jugadores, sel, hit, subs_hechas, salieron)
                estado['team_sel'] = None
            else:
                entra_a_lista = [s_ for s_ in (sel, hit) if s_[0] == 'reserva']
                otro = hit if sel[0] == 'reserva' else sel
                j_res = _jugador_de(alin, jugadores, entra_a_lista[0]) if entra_a_lista else None
                if j_res is not None and getattr(j_res, 'lesion_dias', 0) > 0:
                    _flash(estado, f"{j_res.apellido} está lesionado: no puede jugar")
                else:
                    a_nombre = _jugador_de(alin, jugadores, sel).apellido
                    b_nombre = _jugador_de(alin, jugadores, hit).apellido
                    F.intercambiar(alin, sel, hit)
                    _flash(estado, f"{a_nombre} ⇄ {b_nombre}", 1.5)
                estado['team_sel'] = None

    if ficha is not None:
        if FJ.accion_ventana(ACCIONES_FICHA, [ev.key for ev in popup_keys], popup_click):
            estado.pop('team_ficha', None)
        else:
            letrero = {'campo': "Titular", 'banco': "Banco"}.get(
                next((s_[0] for _r, s_ in hits if _jugador_de(alin, jugadores, s_) is ficha), ''), "En tu plantilla")
            FJ.dibujar_ventana(screen, ficha, ACCIONES_FICHA, mouse_pos, letrero, None, mi_equipo)
    if accion in ('ficha', 'comparar'):       # el elegido o, si no hay, el del cursor
        quien = jsel or (_jugador_de(alin, jugadores, hits[estado.get('team_cursor', 0)][1]) if hits else None)
        if quien is not None and accion == 'ficha':
            estado['team_ficha'] = quien
        elif quien is not None:
            comparar.abrir(estado, quien)
    if ventana_tac:
        TV.manejar(estado, popup_keys, popup_click, _flash)
        TV.dibujar(screen, estado, mouse_pos)
    if ventana_cap:
        texto = CV.manejar(estado, [ev.key for ev in popup_keys], popup_click)
        if texto:
            _flash(estado, texto, 3.0)
        CV.dibujar(screen, estado, mouse_pos)
    if accion == 'tacticas':
        TV.abrir(estado)
    elif accion == 'capitan':
        CV.abrir(estado, jsel)
    elif accion == 'ordenes':
        OP.abrir(estado, mi_equipo, alin, en_partido)
    elif accion == 'soltar':
        estado['team_sel'] = None
    elif accion == 'toggle':
        # v2.3.6: la selección se conserva al cambiar de vista para poder cambiar una
        # reserva por un jugador del banco (antes se soltaba y era imposible).
        estado['team_view'] = 'once' if ver_reservas else 'reservas'
    elif accion == 'auto':
        alin.titulares = F.mejor_once(jugadores, alin.formacion)
        alin.convocados = []
        F.normalizar_convocados(alin, jugadores)
        estado['team_sel'] = None
        _flash(estado, f"Mejor once y banco para {alin.formacion}")
    elif isinstance(accion, tuple) and accion[0] in ('form', 'form_set'):
        if accion[0] == 'form_set':
            alin.formacion = accion[1]
        else:
            i = form_lista.index(alin.formacion) if alin.formacion in form_lista else 0
            alin.formacion = form_lista[(i + accion[1]) % len(form_lista)]
        alin.titulares = F.acomodar_en_puestos(alin.titulares, jugadores, alin.formacion)
        estado['team_sel'] = None
        _flash(estado, f"Formación {alin.formacion}", 1.2)
    elif isinstance(accion, tuple) and accion[0] == 'tact':
        actual = mi_equipo.estilo_dt if mi_equipo.estilo_dt in TACTICAS else TACTICAS[0]
        mi_equipo.estilo_dt = TACTICAS[(TACTICAS.index(actual) + accion[1]) % len(TACTICAS)]
        suyas = O.limpias(mi_equipo.ordenes)
        if any(k in suyas for k in O.PALANCAS):
            _flash(estado, "Cambias de estilo; tus órdenes se quedan", 2.2)
    elif isinstance(accion, tuple) and accion[0] == 'ment':
        mi_equipo.mentalidad = MENTALIDADES[(MENTALIDADES.index(ment) + accion[1]) % len(MENTALIDADES)]
    elif accion == 'confirmar' and en_partido:
        _salir_direccion(estado, es_amistoso, modo_prepartido)
        return ret_screen
    elif accion == 'cancelar' and en_partido:
        if estado.get('sim_tactico_abierto') and _igual_que_al_abrir(estado, mi_equipo, alin, subs_hechas):
            return ret_screen                          # nada que deshacer: Esc (o B) vuelve al partido
        alin.titulares = list(estado.get('_original_alignment', alin.titulares))
        alin.convocados = list(estado.get('_original_convocados', alin.convocados))
        alin.formacion = estado.get('_original_formacion', alin.formacion)
        mi_equipo.estilo_dt = estado.get('_original_estilo', mi_equipo.estilo_dt)
        mi_equipo.mentalidad = estado.get('_original_mentalidad', ment)
        mi_equipo.cobra_libres, mi_equipo.cobra_corners = estado.get(
            '_original_cobradores', (mi_equipo.cobra_libres, mi_equipo.cobra_corners))
        mi_equipo.ordenes = O.limpias(estado.get('_original_ordenes'))
        estado['sim_subs_realizadas'] = int(estado.get('_original_subs', subs_hechas) or 0)
        estado['sim_salieron'] = list(estado.get('_original_salieron', []) or [])
        estado['team_sel'] = None
        _flash(estado, "Cambios deshechos", 1.2)
    elif accion == 'confirmar':
        F.normalizar_convocados(alin, jugadores)
        if alin.es_valida(jugadores):
            mi_equipo.alineacion_activa = alin
            _salir_direccion(estado, es_amistoso, modo_prepartido)
            return ret_screen
        _flash(estado, "El once necesita 1 POR, 3+ DEF, 2+ MED y 1+ DEL", 2.5)
    elif accion == 'cancelar':
        alin.titulares = list(estado.get('_original_alignment', alin.titulares))
        alin.convocados = list(estado.get('_original_convocados', alin.convocados))
        alin.formacion = estado.get('_original_formacion', alin.formacion)
        mi_equipo.estilo_dt = estado.get('_original_estilo', mi_equipo.estilo_dt)
        mi_equipo.mentalidad = estado.get('_original_mentalidad', ment)
        mi_equipo.cobra_libres, mi_equipo.cobra_corners = estado.get(
            '_original_cobradores', (mi_equipo.cobra_libres, mi_equipo.cobra_corners))
        mi_equipo.ordenes = O.limpias(estado.get('_original_ordenes'))
        _salir_direccion(estado, es_amistoso, modo_prepartido)
        return ret_screen
    return None


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Con un partido de copa en curso, las sanciones que cuentan son las de copa (sanciones.py)."""
    from alpha_football.sanciones import en_competicion
    with en_competicion('copa' if estado.get('match_mode') == 'copa' else 'liga'):
        return _render(screen, estado)


def _render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """
    Renderiza la pantalla de Dirección de Equipo en Pygame.
    Retorna la pantalla de destino ('league_screen', 'plantilla_screen', etc.) o None.

    v0.8.3 (F1): si estado['team_equipo_objetivo'] apunta a un equipo distinto del
    usuario, team_screen funciona en MODO VISOR (read-only): muestra la formación y
    alineación del rival en el mismo esquema de campo, sin permitir editar formación,
    táctica ni hacer cambios. Un botón "VOLVER A MI ONCE" permite regresar al modo
    edición del equipo del usuario.
    """
    try:
        # Recuperación de datos del estado
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')

        # v0.8.5: en AMISTOSO, dirección de equipo gestiona el equipo ELEGIDO para el amistoso
        # (amis_local), no el de la última carrera. Aislamiento total de datos entre modos.
        es_amistoso = (estado.get('team_contexto') == 'amistoso')
        # v0.8.6 (Tarea 1): modo prepartido — team_screen muestra un panel compacto sin HUB de
        # carrera, porque se llega aquí desde prepartido (liga/copa/amistoso) y el usuario
        # todavía está eligiendo cómo encarar el partido. La bandera team_modo_prepartido la
        # setea prepartido_screen al pulsar "DIRECCIÓN DE EQUIPO".
        modo_prepartido = bool(estado.get('team_modo_prepartido'))
        ret_screen = "prepartido_screen" if (modo_prepartido or es_amistoso) else "league_screen"
        if es_amistoso:
            mi_equipo = estado.get('amis_mio') or estado.get('amis_local') or mi_equipo

        if not mi_equipo or (not es_amistoso and not liga):
            # v0.8.7.4: si estamos en modo visor (viendo al rival), NUNCA devolver "menu".
            # El usuario explícitamente pidió ver al rival, así que volver a prepartido
            # (si match_mode está seteado) o a league_screen si no.
            _tobj = estado.get('team_equipo_objetivo')
            if _tobj and _tobj is not mi_equipo:
                return "prepartido_screen" if estado.get('match_mode') else "league_screen"
            logger.error("Error: No hay equipo (o liga) en el estado de dirección de equipo.")
            return "prepartido_screen" if (modo_prepartido or es_amistoso) else "menu"

        # Capturar mouse_pos/click_pos ANTES de cualquier early return (v0.8.3:
        # el modo visor sale antes de la sección de eventos y necesita ambos).
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        # v2.3.5: el modo visor (rival) necesita el clic de "VOLVER A MI ONCE".
        # main.py cachea los eventos por frame, así que leerlos aquí NO se los
        # quita al loop de teclado de más abajo (v2.3.2 lo había borrado y el
        # visor quedaba sin salida).
        try:
            for _ev in pygame.event.get():
                if _ev.type == pygame.QUIT:
                    return "quit"
                if _ev.type == pygame.MOUSEBUTTONDOWN and _ev.button == 1:
                    click_pos = _ev.pos
        except Exception:
            pass

        # v0.8.3: detectar si estamos en modo visor (viendo el rival)
        team_objetivo = estado.get('team_equipo_objetivo') or mi_equipo
        view_mode = (team_objetivo is not mi_equipo)

        # En modo visor, generar/recuperar una alineación del rival: los 11 mejores
        # por posición (POR,DEF,MED,DEL) según OVR descendente.
        if view_mode:
            from types import SimpleNamespace
            from alpha_football import formaciones as _F
            # Generar titulares ficticios del rival para mostrar en el campo
            _cuotas = {'POR': 1, 'DEF': 4, 'MED': 4, 'DEL': 2}
            # Objeto alineación "ficticio" para el rival: solo necesitamos los
            # atributos `formacion` y `titulares` que consume _render_team_view_mode.
            # v0.8.3 fix: `Equipo` no tiene `alineacion_activa` y `formaciones` no
            # expone `_Alineacion`; usamos SimpleNamespace como stand-in ligero.
            _f_riv = SimpleNamespace(formacion='4-4-2', titulares=[])
            # Calcular los 11 mejores por posición (los titulares del campo)
            _jugadores_riv = list(getattr(team_objetivo, 'jugadores', []) or [])
            _mejores = []
            for _pos, _qty in _cuotas.items():
                _cands = sorted(
                    [j for j in _jugadores_riv if getattr(j, 'posicion', '') == _pos],
                    key=lambda j: -getattr(j, 'overall', 0)
                )[:_qty]
                _mejores.extend(_cands)
            # Si faltan (p.ej. equipo con 0 jugadores en alguna posición), completar
            if len(_mejores) < 11:
                _resto = sorted(
                    [j for j in _jugadores_riv if j not in _mejores],
                    key=lambda j: -getattr(j, 'overall', 0)
                )
                _mejores.extend(_resto[:11 - len(_mejores)])
            _mejores = _mejores[:11]
            # Mapear los jugadores del rival a índices en su propia lista
            _riv_a_idx = {id(j): i for i, j in enumerate(_jugadores_riv)}
            _f_riv.titulares = [_riv_a_idx.get(id(j), 0) for j in _mejores]

        # Inicialización de alineación activa si no existe (modo edición normal).
        # v0.8.5: en amistoso la alineación vive en el PROPIO equipo (amis_local.alineacion_activa),
        # nunca en estado['alineacion_activa'] (que es la de la carrera) — así no se mezclan datos.
        from alpha_football.models import alineacion_por_defecto
        if es_amistoso:
            alin = getattr(mi_equipo, 'alineacion_activa', None)
            if not alin:
                alin = alineacion_por_defecto(mi_equipo)
                mi_equipo.alineacion_activa = alin
        else:
            alin = estado.get('alineacion_activa')
            if not alin:
                alin = alineacion_por_defecto(mi_equipo)
                estado['alineacion_activa'] = alin

        # v0.7: formación válida del registro.
        if not getattr(alin, 'formacion', None) or not F.existe(alin.formacion):
            alin.formacion = F.FORMACION_DEFECTO

        # v0.8.3 (F1): si estamos en MODO VISOR (viendo al rival), saltamos toda la
        # sección de edición y dibujamos un layout simplificado: solo lista de jugadores
        # del rival + campo con su mejor 11 + botón "VOLVER A MI ONCE".
        if view_mode:
            return _render_team_view_mode(screen, estado, team_objetivo, _f_riv, _mejores,
                                           _jugadores_riv, mouse_pos, click_pos)

        # v2.3.5: al entrar se respalda todo para CANCELAR, el banco queda válido
        # (índices corridos por ventas, lesionados), el once completo y cada titular
        # en un puesto de su posición (slot k del campo = titulares[k]).
        if '_original_formacion' not in estado:
            estado['_original_formacion'] = alin.formacion
            estado['_original_alignment'] = list(alin.titulares)
            estado['_original_convocados'] = list(getattr(alin, 'convocados', []) or [])
            estado['_original_mentalidad'] = getattr(mi_equipo, 'mentalidad', 'normal')
            estado['_original_estilo'] = mi_equipo.estilo_dt
            estado['_original_cobradores'] = (getattr(mi_equipo, 'cobra_libres', 0),
                                              getattr(mi_equipo, 'cobra_corners', 0))
            F.normalizar_convocados(alin, mi_equipo.jugadores)
            if len(set(alin.titulares)) != 11 or not all(0 <= i < len(mi_equipo.jugadores) for i in alin.titulares):
                alin.titulares = F.mejor_once(mi_equipo.jugadores, alin.formacion)
                F.normalizar_convocados(alin, mi_equipo.jugadores)
            if not alin.es_valida(mi_equipo.jugadores):   # lo que armó el user no se toca
                alin.titulares = F.acomodar_en_puestos(alin.titulares, mi_equipo.jugadores, alin.formacion)

        return _render_direccion(screen, estado, mi_equipo, alin, es_amistoso, modo_prepartido,
                                 ret_screen, mouse_pos, click_pos)
    except Exception as error_general:
        logger.error(f"Error general catastrófico en team_screen.render: {error_general}", exc_info=True)
        try:
            screen.fill(M.PAPEL)
            emerg_rect = pygame.Rect(490, 330, 300, 60)
            pygame.draw.rect(screen, M.ROJO, emerg_rect)
            font = pygame.font.Font(None, 24)
            txt = font.render(f"ERROR: {str(error_general)[:25]}. CLIC PARA VOLVER", True, (255, 255, 255))
            screen.blit(txt, txt.get_rect(center=emerg_rect.center))
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "quit"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if emerg_rect.collidepoint(event.pos):
                        return "league_screen"
        except Exception:
            return "league_screen"

    return None
