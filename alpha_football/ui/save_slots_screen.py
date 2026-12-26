# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de Guardado en Slots.
Permite elegir un slot del 1 al 5 para guardar la partida actual antes de salir.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
import logging
import pygame
from typing import Any

# Importación de estilos y utilidades visuales con fallback en caso de error
try:
    from alpha_football.ui.theme import (
        SCREEN_W, SCREEN_H, COLORS, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
    )
except Exception as e_import:
    logger = logging.getLogger(__name__)
    logger.warning(f"Error al importar el tema visual: {e_import}. Usando fallback local en save_slots_screen.")
    SCREEN_W, SCREEN_H = 1280, 720
    COLORS = {
        'bg': (10, 14, 26), 'verde': (0, 255, 136), 'dorado': (255, 215, 0),
        'rojo': (255, 68, 68), 'azul': (0, 191, 255), 'blanco': (255, 255, 255), 'panel': (20, 26, 46)
    }
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
    def draw_button(screen, rect, text, hover): 
        pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=6)
        return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

logger = logging.getLogger(__name__)

def estado_juego_actual(estado: dict):
    """v3.6.0: EstadoJuego de la partida en curso (lo que se guarda en un slot)."""
    from alpha_football import save
    from alpha_football.models import EstadoJuego
    liga, mi_equipo = estado.get('liga'), estado.get('mi_equipo')
    alin = estado.get('alineacion_activa')
    datos_estado = {
        "ligas": [liga.to_dict()],
        "copas": [c.to_dict() for c in estado.get("copas", [])],
        "equipo_usuario_id": mi_equipo.id,
        "liga_usuario_id": liga.tipo,
        "temporada": estado.get("temporada", 1),
        "historial": estado.get("historial", []),
        "transfer_log": estado.get("transfer_log", []),
        "pantalla_actual": "temporada",
        "alineacion_activa": {
            "titulares": list(alin.titulares),
            "formacion": str(alin.formacion),
            "convocados": list(getattr(alin, 'convocados', []) or []),
        } if alin else None,
        "dt_nombre": estado.get("dt_nombre", ""),
        "dt_nacionalidad": estado.get("dt_nacionalidad", ""),
        # v3.8.0: la copa se guarda en datos_carrera["copas"]; las claves viejas copa_* ya no.
        "copa_clasificado": estado.get("copa_clasificado"),
        "copa_user_en_copa": estado.get("copa_user_en_copa"),
        "copa_clasificado_motivo": estado.get("copa_clasificado_motivo", ""),
        "copa_mejor_fase_temp": estado.get("copa_mejor_fase_temp"),
        # v2.3.5: 1ª/2ª división (antes no se guardaban aquí)
        **save.campos_divisiones(estado),
    }
    estado_juego = EstadoJuego.from_dict(datos_estado)
    return estado_juego


def guardar_slot(estado: dict, slot_n: int) -> None:
    """v3.6.0: guarda la partida en el slot `slot_n` y lo marca como activo (lanza si falla)."""
    from alpha_football import save
    from alpha_football.ui import pantalla_carga
    pantalla_carga.mostrar("GUARDANDO PARTIDA", f"Slot {slot_n}")
    try:
        estado_juego = estado_juego_actual(estado)
        liga, mi_equipo = estado.get('liga'), estado.get('mi_equipo')
        nombre_guardado = f"{mi_equipo.corto} (T{estado_juego.temporada} J{liga.jornada_actual})"
        save.guardar_en_slot(estado_juego, slot_n, nombre_guardado)
    finally:
        pantalla_carga.cerrar()
    estado['slot_activo'] = slot_n


# v3.9.0: rects expuestos (ayuda H)
R_PANEL = pygame.Rect(24, 64, 1232, 632)
R_VOLVER = pygame.Rect(M.R_VOLVER)
R_SALIR = pygame.Rect(40, 640, 260, 46)
R_DETALLES = pygame.Rect(660, 116, 580, 500)


def rect_slot(i: int) -> pygame.Rect:
    """v3.9.0: botón del slot i (0-4)."""
    return pygame.Rect(40, 116 + i * 102, 1200, 94)


def _fecha(hdr: dict) -> str:
    from datetime import datetime
    try:
        f = datetime.fromisoformat(str(hdr.get('fecha_guardado')))
    except ValueError:
        return "Guardada"
    meses = ('ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic')
    return f"Guardada el {f.day} de {meses[f.month - 1]}, {f:%H:%M}"


def _tapa_otra(estado: dict, hdr: dict | None) -> bool:
    """¿Guardar ahí borra la carrera de otro club o de otro DT?"""
    return bool(hdr) and (hdr.get('equipo_nombre') != getattr(estado.get('mi_equipo'), 'nombre', None)
                          or str(hdr.get('dt_nombre') or '') != str(estado.get('dt_nombre') or ''))


def _slot(screen, estado: dict, r: pygame.Rect, n: int, hdr: dict | None, foco: bool, encima: bool) -> None:
    """Una casilla: el color del club con su escudo, quién va, cómo va y, si está elegida, qué pasa al guardar."""
    from alpha_football import identidad, save
    if not hdr:
        pygame.draw.rect(screen, M.TONO if foco or encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.ROJO if foco else M.GRIS_CLARO, r, 4 if foco else 2)
        M.texto(screen, n, (r.x + 40, r.centery), 58, 'titulo', M.TINTA if foco else M.GRIS, 'center')
        M.texto(screen, "Espacio libre", (r.x + 240, r.centery - 14), 28, 'negrita', ancla='midleft')
        M.texto(screen, "Aquí cabe otra gloria (u otro despido).", (r.x + 240, r.centery + 18), 18, 'texto', M.GRIS, 'midleft')
        if foco:
            M.boton(screen, (r.right - 236, r.centery - 24, 216, 48), "Guardar aquí", encima, principal=True)
        return
    club = hdr.get('equipo_nombre', '—')
    ficha = identidad.de(club)
    pygame.draw.rect(screen, M.TINTA, r)
    corte = 34
    base = [(r.x, r.y), (r.x + 176 + corte, r.y), (r.x + 176, r.bottom - 1), (r.x, r.bottom - 1)]
    M.poligono(screen, base, ficha['principal'])
    M.poligono(screen, [(r.x + 176 + corte, r.y), (r.x + 188 + corte, r.y), (r.x + 188, r.bottom - 1), (r.x + 176, r.bottom - 1)], ficha['secundario'])
    claro = sum(k * v for k, v in zip((.3, .59, .11), ficha['principal'])) > 150
    M.texto(screen, n, (r.x + 40, r.centery), 58, 'titulo', M.TINTA if claro else M.PAPEL, 'center')
    M.insignia(screen, club, (r.x + 126, r.centery), 70)
    x = r.x + 240
    M.texto(screen, club, (x, r.y + 28), 30, 'titulo', M.PAPEL, 'midleft', 380, 20)
    quien = str(hdr.get('dt_nombre') or '').strip(' —')
    M.texto(screen, f"Dirige {quien}" if quien else "Sin nombre de DT", (x, r.y + 55), 18, 'negrita', M.PAPEL, 'midleft', 380)
    M.texto(screen, "La que estás jugando" if estado.get('slot_activo') == n else _fecha(hdr), (x, r.y + 77), 16, 'texto', M.GRIS_CLARO, 'midleft', 380)
    x = r.x + 640
    res = save.resumen_de({**hdr, 'slot': n}) or {}
    plata = f"${int(hdr.get('presupuesto', 0) or 0) / 1_000_000:.1f}M"
    M.texto(screen, f"Temporada {hdr.get('temporada', 1)}, jornada {hdr.get('jornada', 1)}", (x, r.y + 28), 21, 'negrita', M.PAPEL, 'midleft', 290)
    M.texto(screen, f"{res['puesto']}º de {res['equipos']}  ·  {plata} en caja" if res.get('puesto') else f"{plata} en caja", (x, r.y + 53), 18, 'texto',
            M.PAPEL, 'midleft', 290)
    for i, g in enumerate(str(res.get('forma') or '')):
        q = pygame.Rect(x + i * 24, r.y + 68, 20, 18)
        pygame.draw.rect(screen, M.PAPEL if g == 'G' else M.GRIS if g == 'E' else M.ROJO, q)
        M.texto(screen, g, q.center, 14, 'negrita', M.TINTA if g == 'G' else M.PAPEL, 'center')
    if foco:
        tapa = _tapa_otra(estado, hdr)
        M.boton(screen, (r.right - 236, r.y + (12 if tapa else 23), 216, 48), "Reemplazar" if tapa else "Guardar aquí", encima, principal=True)
        if tapa:
            M.texto(screen, "Se pierde esta carrera", (r.right - 128, r.bottom - 17), 16, 'negrita', M.ROJO_CLARO, 'center', 216)
        pygame.draw.rect(screen, M.ROJO, r, 4)
    elif encima:
        pygame.draw.rect(screen, M.ROJO, r, 3)


def render(screen: pygame.Surface, estado: dict) -> str | None:
    """
    Dibuja la interfaz de selección de slots para guardar partida.
    Retorna la siguiente pantalla a cargar, o None para seguir en esta pantalla.
    """
    try:
        from alpha_football import save
        from alpha_football.models import EstadoJuego
    except Exception as e_models:
        logger.critical(f"Error crítico al importar modelos y save: {e_models}. Volviendo al menú principal.")
        # Retorno de fallback seguro para asegurar la continuidad de ejecución
        return "menu"

    try:
        # Obtener los objetos del estado actual
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')

        # Si no hay partida cargada para guardar, volvemos de inmediato
        if not liga or not mi_equipo:
            logger.warning("No hay partida activa para guardar en save_slots_screen. Retornando al menú.")
            return "menu"

        # Intentar listar las cabeceras de los 5 slots
        try:
            cabeceras = save.listar_slots()
        except Exception as e_list:
            logger.error(f"No se pudieron listar los slots de guardado: {e_list}. Inicializando lista vacía.")
            cabeceras = [None] * 5

        # Capturar la posición del mouse y procesar la cola de eventos del frame
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        # v3.6.0: teclado — ↑/↓ slot, Enter guarda, Supr borra (con confirmación), Esc vuelve
        foco = int(estado.get('slot_foco', 0) or 0) % 5
        elegido = None
        retorno = 'menu' if estado.get('salir_tras_guardar') else estado.get('save_slots_return', 'league_screen')

        try:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    # Enviar el evento de salida para que sea procesado por main.py
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
                    return "quit"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    click_pos = event.pos
                elif event.type == pygame.KEYDOWN:
                    if estado.get('slot_borrar'):
                        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_DELETE):
                            n_borrar = estado.pop('slot_borrar')
                            try:
                                save.eliminar_slot(n_borrar)
                                if estado.get('slot_activo') == n_borrar:
                                    estado.pop('slot_activo', None)
                                cabeceras = save.listar_slots()
                            except Exception as e_del:
                                logger.error(f"No se pudo borrar el slot {n_borrar}: {e_del}")
                        elif event.key == pygame.K_ESCAPE:
                            estado.pop('slot_borrar', None)
                        continue
                    if event.key == pygame.K_ESCAPE:
                        estado.pop('salir_tras_guardar', None)
                        return estado.get('save_slots_return', 'league_screen')
                    if event.key in (pygame.K_UP, pygame.K_DOWN):
                        foco = (foco + (-1 if event.key == pygame.K_UP else 1)) % 5
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        elegido = foco
                    elif event.key == pygame.K_DELETE:
                        estado['slot_borrar'] = foco + 1
            estado['slot_foco'] = foco
        except Exception as e_events:
            logger.error(f"Error en el ciclo de eventos del frame en save_slots_screen: {e_events}")

        # 1. Fondo y encabezado
        draw_gradient_bg(screen)
        volver_rect = R_VOLVER
        M.cabecera(screen, "Guardar partida", mouse_pos, f"{mi_equipo.nombre}, temporada {estado.get('temporada', 1)}, jornada {liga.jornada_actual}",
                   mi_equipo, volver_rect)
        M.texto(screen, "Elige dónde guardar. Después sigues jugando donde ibas.", (40, 88), 20,
                'negrita', ancla='midleft')

        # 4. Dibujar la lista de slots
        for i in range(5):
            slot_n = i + 1
            slot_rect = rect_slot(i)

            hdr = cabeceras[i] if i < len(cabeceras) else None

            con_foco = i == foco and not navegacion.activa(estado)     # v3.6.0: foco de teclado
            _slot(screen, estado, slot_rect, slot_n, hdr, con_foco, slot_rect.collidepoint(mouse_pos))
            navegacion.registrar(slot_rect, principal=i == foco,
                                 al_enfocar=lambda n=i: estado.__setitem__('slot_foco', n))

            # Procesar el click en un slot para realizar el guardado
            if (click_pos and slot_rect.collidepoint(click_pos)) or elegido == i:
                from alpha_football.ui import pantalla_carga
                pantalla_carga.mostrar("GUARDANDO PARTIDA", f"Slot {slot_n}")
                try:
                    estado_juego = None
                    estado_juego = estado_juego_actual(estado)
                    
                    # Nombre descriptivo para el slot (ej. "Millonarios (T1 J3)")
                    nombre_guardado = f"{mi_equipo.corto} (T{estado_juego.temporada} J{liga.jornada_actual})"
                    save.guardar_en_slot(estado_juego, slot_n, nombre_guardado)
                    logger.info(f"Partida guardada de forma atómica en el slot {slot_n}.")
                    
                    # Recordar el slot activo para futuros autoguardados
                    estado['slot_activo'] = slot_n
                    pantalla_carga.cerrar()
                    # v2.4.0: guardar ya no saca de la partida; se vuelve al hub con un aviso.
                    from alpha_football.ui.league_screen import _toast
                    _toast(estado, f"Guardado en slot {slot_n}")
                    estado.pop('salir_tras_guardar', None)      # v3.6.0: GUARDAR Y SALIR sin slot
                    return retorno
                except Exception as e_save_error:
                    logger.error(f"Fallo al guardar en el slot {slot_n}: {e_save_error}. Intentando fallback.")
                    from alpha_football.ui.league_screen import _toast
                    # Fallback de emergencia: guardar en el slot por defecto alpha_football_save.json
                    try:
                        save.guardar_partida(estado_juego)
                        logger.info("Guardado alternativo en ruta por defecto exitoso.")
                        _toast(estado, "Guardado en el archivo por defecto (falló el slot)", color='dorado')
                    except Exception as e_fatal:
                        logger.critical(f"No se pudo guardar la partida con ningún método: {e_fatal}.")
                        _toast(estado, "No se pudo guardar la partida", color='rojo')
                    pantalla_carga.cerrar()
                    estado.pop('salir_tras_guardar', None)
                    return estado.get('save_slots_return', 'league_screen')

        # 5. VOLVER (en el encabezado) cancela la acción
        if click_pos and volver_rect.collidepoint(click_pos):
            estado.pop('salir_tras_guardar', None)
            pantalla_retorno = estado.get('save_slots_return', 'league_screen')
            return pantalla_retorno

        # v2.4.0: salir al menú es una acción aparte (guardar ya no sale).
        salir_rect = R_SALIR
        draw_button(screen, salir_rect, "SALIR AL MENÚ", salir_rect.collidepoint(mouse_pos))
        if click_pos and salir_rect.collidepoint(click_pos):
            estado.pop('salir_tras_guardar', None)
            return "menu"

        # v3.6.0: ayuda de teclado / confirmación de borrado
        if estado.get('slot_borrar'):
            M.aviso(screen, f"¿Borrar el slot {estado['slot_borrar']}? Enter/Supr confirma · Esc cancela",
                    (760, salir_rect.centery), True)
        else:
            M.texto(screen, "↑↓ elegir · Enter guardar · Supr borrar · Esc volver", (1240, salir_rect.centery), 18,
                    'texto', M.GRIS, 'midright')

        return None
    except Exception as e_fatal_render:
        logger.error(f"Error catastrófico en el render de save_slots_screen: {e_fatal_render}. Continuando al menú.")
        return "menu"
