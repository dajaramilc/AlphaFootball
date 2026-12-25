# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de Opciones (Fase 7).
Centraliza el control de volumen (ya no hay widget flotante global), el toggle de
música y el importador de música de YouTube (yt-dlp asíncrono). Persiste preferencias.
"""
from __future__ import annotations

from alpha_football.ui import rueda
from alpha_football import sonidos
from alpha_football.ui import explicaciones, manga as M, navegacion, volumen as V
import logging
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

logger = logging.getLogger(__name__)

# v3.6.0: elementos navegables con ↑/↓ (orden visual). ←/→ ajustan el volumen, Enter activa.
ITEMS_OPCIONES = ['volumen', 'importar', 'pantalla', 'texto_grande', 'daltonicos', 'animaciones', 'explicaciones',
                  'sonidos', 'volver', 'playlist']
# columna «Lectura fácil»: (clave, rótulo, para qué sirve)
AJUSTES = (('pantalla', "PANTALLA COMPLETA", "Ocupa todo el monitor, como los grandes."),
           ('texto_grande', "TEXTO GRANDE", "La letra chica sube un par de puntos."),
           ('daltonicos', "COLORES PARA DALTÓNICOS", "Lo rojo lleva además trama, puntos o letra."),
           ('animaciones', "MENOS MOVIMIENTO", "Sin temblores, parpadeos ni transiciones."),
           ('explicaciones', "EXPLICACIONES", "Un cartel al quedarte quieto sobre un dato."),
           ('sonidos', "SONIDOS", "Los del menú y el grito de gol de la hinchada."))


def items_opciones(estado: dict) -> list:
    """v4.2.0: en carrera (no en amistoso) se suma GUARDAR PARTIDA (antes estaba en la barra del hub)."""
    if estado.get('mi_equipo') is not None and estado.get('match_mode') != 'amistoso':
        return ITEMS_OPCIONES[:-1] + ['guardar'] + ITEMS_OPCIONES[-1:]
    return list(ITEMS_OPCIONES)


def rects_opciones() -> dict:
    """v3.9.0: rects de la pantalla de opciones (los usa también la ayuda H)."""
    panel = pygame.Rect(24, 64, 720, 632)
    lectura = pygame.Rect(760, 64, SCREEN_W - 784, 632)
    lista = pygame.Rect(SCREEN_W // 2 - 360, 72, 720, 616)        # la vista playlist
    r = {
        'panel': panel,
        'lectura': lectura,
        'volumen': pygame.Rect(panel.left + 48, 120, 624, 102),
        'mute': pygame.Rect(panel.left + 60, 132, 60, 56),
        'menos': pygame.Rect(panel.left + 132, 140, 44, 48),
        'barra': pygame.Rect(panel.left + 192, 132, 300, 56),
        'mas': pygame.Rect(panel.left + 506, 140, 44, 48),
        'input': pygame.Rect(panel.left + 60, 296, 470, 50),      # v3.9.0: "BUSCAR" no cabía en 90 px
        'descargar': pygame.Rect(panel.left + 545, 296, 120, 50),
        'resultados': pygame.Rect(panel.left + 60, 384, 605, 5 * 30),
        # v4.2.0: botones abajo (GUARDAR solo en carrera)
        'volver': pygame.Rect(M.R_VOLVER),                     # en el encabezado
        'playlist': pygame.Rect(panel.right - 270, panel.bottom - 66, 230, 48),
        'guardar': pygame.Rect(panel.left + 40, panel.bottom - 66, 230, 48),
        # vista playlist
        'panel_lista': lista,
        'canciones': pygame.Rect(lista.left + 60, 175, 600, 6 * 50),
        'prev': pygame.Rect(lista.left + 60, lista.bottom - 115, 120, 36),
        'next': pygame.Rect(lista.right - 180, lista.bottom - 115, 120, 36),
    }
    for i, (clave, _t, _d) in enumerate(AJUSTES):
        r[clave] = pygame.Rect(lectura.x + 24, 118 + i * 94, lectura.width - 48, 48)
    return r


def _encendido(estado: dict, clave: str) -> bool:
    if clave == 'pantalla':
        return bool(estado.get('pantalla_completa'))
    if clave == 'animaciones':                       # el botón dice «menos movimiento»
        return not estado.get('animaciones', True)
    if clave == 'explicaciones':
        return explicaciones.activas(estado)
    if clave == 'sonidos':
        return sonidos.activos()
    return M.LECTURA[clave]


def _alternar(estado: dict, clave: str) -> None:
    if clave == 'pantalla':
        alternar_pantalla_completa(estado)
    elif clave == 'animaciones':
        alternar_animaciones(estado)
    else:
        nuevo = not _encendido(estado, clave)
        if clave == 'explicaciones':
            estado['explicaciones'] = nuevo
        elif clave == 'sonidos':
            sonidos.activar(nuevo)
        else:
            M.fijar_lectura(**{clave: nuevo})
        try:
            from alpha_football import audio
            audio.guardar_preferencias({clave: nuevo})
        except Exception as e:
            logger.error(f"No se pudo guardar la preferencia {clave}: {e}")


def render(screen, estado: dict):
    """Pantalla de opciones. Retorna estado['options_return'] (def. 'menu') al salir, o None."""
    try:
        from alpha_football import audio
    except Exception:
        audio = None

    # Inicialización perezosa del campo de texto del importador y sub-vista
    estado.setdefault('opt_url', "")
    estado.setdefault('opt_input_activo', False)
    estado.setdefault('opt_view', 'main')
    estado.setdefault('playlist_page', 0)
    items = items_opciones(estado)   # v4.2.0: con GUARDAR en carrera
    estado['opt_foco'] = int(estado.get('opt_foco', 0) or 0) % len(items)   # v3.6.0

    mouse_pos = pygame.mouse.get_pos()
    volumen = getattr(audio, 'CURRENT_VOLUME', estado.get('volumen', 0.5)) if audio else 0.5

    # --- Rects de la UI ---
    _r = rects_opciones()                                     # v3.9.0
    panel = _r['panel']
    rect_menos, rect_mute, rect_mas = _r['menos'], _r['mute'], _r['mas']
    rect_input, rect_descargar = _r['input'], _r['descargar']
    rect_volver, rect_playlist = _r['volver'], _r['playlist']
    # v3.9.0: escribiendo la URL / canción, H se escribe (no abre la ayuda)
    estado['texto_activo'] = bool(estado.get('opt_input_activo')) and estado.get('opt_view') != 'playlist'

    # --- VISTA: PLAYLIST INTERNA ---
    if estado.get('opt_view') == 'playlist':
        canciones = []
        try:
            import os
            if audio and hasattr(audio, 'MUSIC_DIR') and os.path.exists(audio.MUSIC_DIR):
                canciones = [
                    os.path.normpath(os.path.join(audio.MUSIC_DIR, f))
                    for f in os.listdir(audio.MUSIC_DIR)
                    if f.lower().endswith(('.mp3', '.wav', '.ogg', '.m4a'))
                ]
            else:
                canciones = list(getattr(audio, 'PLAYLIST', []))
            canciones.sort(key=lambda x: os.path.basename(x).lower())
        except Exception as e_lst:
            logger.error(f"Error al listar canciones en options_screen: {e_lst}")
            canciones = []

        panel = _r['panel_lista']
        items_por_pagina = 6
        total_paginas = max(1, (len(canciones) + items_por_pagina - 1) // items_por_pagina)
        
        pagina = min(estado.get('playlist_page', 0), total_paginas - 1)
        pagina = max(0, pagina)
        estado['playlist_page'] = pagina
        
        start_idx = pagina * items_por_pagina
        actuales = canciones[start_idx : start_idx + items_por_pagina]

        rect_prev, rect_next = _r['prev'], _r['next']
        rueda.zona(panel, pagina, 1, total_paginas, lambda n: estado.__setitem__('playlist_page', n), paso=1)
        rect_volver_opts = rect_volver

        del_rects = []
        for idx, path in enumerate(actuales):
            y_pos = 175 + idx * 50
            del_rect = pygame.Rect(panel.right - 150, y_pos + 4, 90, 32)
            del_rects.append((del_rect, path))

        click_pos = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.event.post(event)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                cp = event.pos
                if rect_volver_opts.collidepoint(cp):
                    estado['opt_view'] = 'main'
                elif rect_prev.collidepoint(cp):
                    estado['playlist_page'] = max(0, pagina - 1)
                elif rect_next.collidepoint(cp):
                    estado['playlist_page'] = min(total_paginas - 1, pagina + 1)
                else:
                    for r_del, p_path in del_rects:
                        if r_del.collidepoint(cp):
                            if audio and hasattr(audio, 'eliminar_pista'):
                                audio.eliminar_pista(p_path)
                            else:
                                try:
                                    if os.path.exists(p_path):
                                        os.remove(p_path)
                                except Exception as e_del:
                                    logger.error(f"Fallo al eliminar pista: {e_del}")
                            break
            elif event.type == pygame.KEYDOWN:
                # v2.3.3: teclado global en playlist. Esc vuelve, ←→ pagina.
                if event.key == pygame.K_ESCAPE:
                    estado['opt_view'] = 'main'
                elif event.key == pygame.K_LEFT and total_paginas > 1:
                    estado['playlist_page'] = max(0, pagina - 1)
                elif event.key == pygame.K_RIGHT and total_paginas > 1:
                    estado['playlist_page'] = min(total_paginas - 1, pagina + 1)

        # Dibujo Playlist
        draw_gradient_bg(screen)
        M.cabecera(screen, "Playlist", mouse_pos, f"{len(canciones)} canciones", None, None)
        draw_panel(screen, panel)
        M.titulo_bloque(screen, panel, "La música del vestuario", "Esc vuelve", 40)
        
        if not canciones:
            M.vacio(screen, panel, 'disco', "Silencio de velorio.", "No hay canciones en la carpeta 'music/': impórtalas en Opciones.")
        else:
            for idx, p_path in enumerate(actuales):
                y_pos = 175 + idx * 50
                row_rect = pygame.Rect(panel.left + 60, y_pos, 600, 40)
                
                # Dibujar fondo de fila
                M.franja(screen, row_rect, idx)

                # Nombre legible de la canción
                legible = ""
                if audio and hasattr(audio, '_titulo_legible'):
                    legible = audio._titulo_legible(p_path)
                else:
                    legible = os.path.splitext(os.path.basename(p_path))[0]
                mostrado = legible[:48]
                draw_text(screen, mostrado, (row_rect.left + 15, row_rect.top + 10), size='sm', color='blanco')
                
                # Botón de eliminar
                r_del = next(r for r, p in del_rects if p == p_path)
                navegacion.registrar(r_del, 'BORRAR')
                hov_del = r_del.collidepoint(mouse_pos)
                M.boton(screen, r_del, "BORRAR", hov_del, registrar=False)

            # Paginador
            if total_paginas > 1:
                draw_button(screen, rect_prev, "ANTERIOR", rect_prev.collidepoint(mouse_pos))
                draw_button(screen, rect_next, "SIGUIENTE", rect_next.collidepoint(mouse_pos))
                p_txt = f"Pág. {pagina + 1} de {total_paginas}"
                draw_text(screen, p_txt, (panel.centerx - 50, panel.bottom - 108), size='sm', color='azul')

        draw_button(screen, rect_volver_opts, "VOLVER", rect_volver_opts.collidepoint(mouse_pos))
        return None

    # Resultados de búsqueda por nombre (clicables) para elegir cuál descargar.
    resultados = audio.resultados_busqueda() if (audio and hasattr(audio, 'resultados_busqueda')) else []
    res_rects = [(pygame.Rect(panel.left + 60, 384 + i * 30, 605, 28), r) for i, r in enumerate(resultados[:5])]

    # --- Eventos ---
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.event.post(event)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cp = event.pos
            estado['opt_input_activo'] = rect_input.collidepoint(cp)
            _elegido = next((r for rr, r in res_rects if rr.collidepoint(cp)), None)
            if _elegido is not None and audio:
                # Descargar SOLO el resultado elegido y limpiar la lista.
                audio.descargar_url_async(_elegido['url'])
                if hasattr(audio, 'limpiar_busqueda'):
                    audio.limpiar_busqueda()
                estado['opt_url'] = ""
            elif audio and rect_menos.collidepoint(cp):
                audio.set_volume(max(0.0, volumen - 0.1)); _persistir(audio, estado)
            elif audio and rect_mas.collidepoint(cp):
                audio.set_volume(min(1.0, volumen + 0.1)); _persistir(audio, estado)
            elif audio and _r['barra'].collidepoint(cp):
                estado['opt_vol_arrastre'] = True
                audio.set_volume(V.volumen_en(_r['barra'], cp[0])); _persistir(audio, estado)
            elif audio and rect_mute.collidepoint(cp):
                if volumen > 0.0:
                    estado['last_non_zero_volume'] = volumen; audio.set_volume(0.0)
                else:
                    audio.set_volume(estado.get('last_non_zero_volume', 0.5))
                _persistir(audio, estado)
            elif rect_descargar.collidepoint(cp):
                if audio:
                    _iniciar_descarga(audio, estado['opt_url'])
                    estado['opt_url'] = ""
            elif rect_playlist.collidepoint(cp):
                estado['opt_view'] = 'playlist'
                estado['playlist_page'] = 0
            elif any(_r[k].collidepoint(cp) for k, _t, _d in AJUSTES):
                _alternar(estado, next(k for k, _t, _d in AJUSTES if _r[k].collidepoint(cp)))
            elif rect_volver.collidepoint(cp):
                _persistir(audio, estado)
                return estado.get('options_return', 'menu')
            elif 'guardar' in items and rects_opciones()['guardar'].collidepoint(cp):   # v4.2.0
                _persistir(audio, estado)
                return _abrir_guardar(estado)
        elif event.type == pygame.KEYDOWN and not estado['opt_input_activo']:
            # v2.3.5: atajos solo si NO se está escribiendo en el campo de texto
            # (v2.3.3 los puso antes y el campo quedó sin teclado ni Ctrl+V).
            # v2.3.3: atajos de teclado globales en opciones.
            # Esc vuelve al menu. - y + ajustan volumen. m = mute. Enter = pegar resultado #1.
            item = items[estado['opt_foco']]
            if navegacion.activa(estado) and event.key in navegacion.FLECHAS:
                continue                 # en el borde: el foco por dirección no tiene a dónde ir
            if event.key == pygame.K_ESCAPE:
                _persistir(audio, estado)
                return estado.get('options_return', 'menu')
            elif event.key in (pygame.K_UP, pygame.K_DOWN):          # v3.6.0: foco con ↑/↓
                paso = -1 if event.key == pygame.K_UP else 1
                estado['opt_foco'] = (estado['opt_foco'] + paso) % len(items)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and item == 'volumen' and audio:
                delta = -0.1 if event.key == pygame.K_LEFT else 0.1
                audio.set_volume(max(0.0, min(1.0, volumen + delta))); _persistir(audio, estado)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if item == 'volumen' and audio:                       # Enter en volumen = silenciar
                    if volumen > 0.0:
                        estado['last_non_zero_volume'] = volumen; audio.set_volume(0.0)
                    else:
                        audio.set_volume(estado.get('last_non_zero_volume', 0.5))
                    _persistir(audio, estado)
                elif item == 'importar':
                    estado['opt_input_activo'] = True
                elif item in [k for k, _t, _d in AJUSTES]:
                    _alternar(estado, item)
                elif item == 'playlist':
                    estado['opt_view'] = 'playlist'
                    estado['playlist_page'] = 0
                elif item == 'volver':
                    _persistir(audio, estado)
                    return estado.get('options_return', 'menu')
                elif item == 'guardar':
                    _persistir(audio, estado)
                    return _abrir_guardar(estado)
            elif event.key == pygame.K_MINUS and audio:
                audio.set_volume(max(0.0, volumen - 0.1)); _persistir(audio, estado)
            elif event.key == pygame.K_EQUALS and audio:
                audio.set_volume(min(1.0, volumen + 0.1)); _persistir(audio, estado)
            elif event.key == pygame.K_m and audio:
                if volumen > 0.0:
                    estado['last_non_zero_volume'] = volumen; audio.set_volume(0.0)
                else:
                    audio.set_volume(estado.get('last_non_zero_volume', 0.5))
                _persistir(audio, estado)
        elif event.type == pygame.KEYDOWN and estado['opt_input_activo']:
            es_ctrl = bool(event.mod & pygame.KMOD_CTRL)
            if es_ctrl and event.key == pygame.K_v:
                # Pegar desde el portapapeles (Ctrl+V): es lo que pedía Diego, antes no existía.
                pegado = _leer_portapapeles()
                if pegado:
                    pegado = pegado.replace("\n", "").replace("\r", "").strip()
                    estado['opt_url'] = (estado['opt_url'] + pegado)[:200]
            elif event.key == pygame.K_BACKSPACE:
                estado['opt_url'] = estado['opt_url'][:-1]
            elif event.key == pygame.K_ESCAPE:                           # v3.6.0: suelta el campo
                estado['opt_input_activo'] = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if audio:
                    _iniciar_descarga(audio, estado['opt_url']); estado['opt_url'] = ""
            elif event.unicode and event.unicode.isprintable() and len(estado['opt_url']) < 200:
                estado['opt_url'] += event.unicode

    if estado.get('opt_vol_arrastre') and audio:          # el dedo sigue puesto en las barras
        if pygame.mouse.get_pressed()[0]:
            audio.set_volume(V.volumen_en(_r['barra'], mouse_pos[0]))
        else:
            estado.pop('opt_vol_arrastre')
            _persistir(audio, estado)
    if audio:
        volumen = audio.CURRENT_VOLUME

    # --- Dibujo ---
    draw_gradient_bg(screen)
    M.cabecera(screen, "Opciones", mouse_pos, "Flechas mover · Enter elegir · Esc volver", estado.get('mi_equipo'), None)
    draw_panel(screen, panel)
    M.titulo_bloque(screen, panel, "Sonido y música", "", 40)
    lectura = _r['lectura']
    draw_panel(screen, lectura)
    M.titulo_bloque(screen, lectura, "Ajustes", "", 40)
    for clave, rotulo, ayuda in AJUSTES:
        r = _r[clave]
        si = _encendido(estado, clave)
        M.boton(screen, r, f"{rotulo}: {'SÍ' if si else 'NO'}", r.collidepoint(mouse_pos), marcado=si)
        M.texto(screen, ayuda, (r.x, r.bottom + 14), 16, color=M.GRIS, ancla='midleft', ancho=r.width)

    # Volumen
    M.boton(screen, rect_mute, "", rect_mute.collidepoint(mouse_pos))
    navegacion.registrar(rect_mute, 'SILENCIAR')
    V.altavoz(screen, rect_mute.center, volumen, M.PAPEL if M.es_oscuro(screen, rect_mute) else M.TINTA)
    V.boton_signo(screen, rect_menos, False, rect_menos.collidepoint(mouse_pos), principal=True)
    barra = _r['barra']
    V.barras(screen, barra, volumen,
             V.nivel(V.volumen_en(barra, mouse_pos[0])) if barra.collidepoint(mouse_pos) else 0)
    V.boton_signo(screen, rect_mas, True, rect_mas.collidepoint(mouse_pos))
    V.numero(screen, volumen, (_r['volumen'].right - 6, 162), 58)
    M.texto(screen, "Toca o arrastra las barras. También con + y − en todo el juego.", (rect_mute.x, 206), 16,
            color=M.GRIS, ancla='midleft')

    # Importador de música
    draw_text(screen, "IMPORTAR MÚSICA (URL o nombre de canción)", (panel.left + 60, 256), size='md', color='blanco')
    borde_input = COLORS.get('verde', (0, 255, 136)) if estado['opt_input_activo'] else COLORS.get('azul', (0, 191, 255))
    navegacion.registrar(rect_input, 'IMPORTAR', campo='texto', ok_enter=True)
    pygame.draw.rect(screen, COLORS['caja'], rect_input)
    pygame.draw.rect(screen, borde_input, rect_input, width=2)
    txt = estado['opt_url'] or "Pega una URL (Ctrl+V) o escribe una canción…"
    txt_color = 'blanco' if estado['opt_url'] else 'azul'
    mostrado = txt[-46:] if len(txt) > 46 else txt
    draw_text(screen, mostrado, (rect_input.left + 10, rect_input.top + 14), size='sm', color=txt_color)
    # Botón dinámico: BAJAR (si es URL) o BUSCAR (si es un nombre).
    label_btn = "BAJAR" if _es_url(estado['opt_url']) else "BUSCAR"
    draw_button(screen, rect_descargar, label_btn, rect_descargar.collidepoint(mouse_pos))

    # Línea de estado: prioriza la búsqueda; si no, la descarga.
    msg_line, color_line = None, 'blanco'
    if audio:
        sb = audio.estado_busqueda() if hasattr(audio, 'estado_busqueda') else {}
        st = audio.estado_descarga()
        if sb.get('mensaje'):
            msg_line, color_line = sb['mensaje'], ('dorado' if sb.get('activo') else 'verde')
        elif st.get('mensaje'):
            msg_line = st['mensaje']
            color_line = 'dorado' if st.get('activo') else ('verde' if 'Listo' in st['mensaje'] else 'blanco')
    if msg_line:
        draw_text(screen, msg_line, (panel.left + 60, 358), size='sm', color=color_line)

    if not res_rects and not msg_line:
        M.vacio(screen, (panel.x, 392, panel.width, 220), 'disco', "El DJ está esperando.",
                "Busca una canción y los resultados salen aquí.")

    # Resultados de búsqueda clicables: título — canal [mm:ss]. Clic = descargar ese.
    for rr, r in res_rects:
        navegacion.registrar(rr, 'RESULTADO')
        hov = rr.collidepoint(mouse_pos)
        try:
            pygame.draw.rect(screen, COLORS['sel'] if hov else COLORS['caja'], rr)
            pygame.draw.rect(screen, COLORS.get('verde', (0, 255, 136)) if hov else COLORS.get('azul', (0, 191, 255)),
                             rr, width=1)
        except Exception:
            pass
        dur = r.get('duration')
        dur_txt = f"  [{int(dur) // 60}:{int(dur) % 60:02d}]" if isinstance(dur, (int, float)) and dur else ""
        etiqueta = r.get('title', '')[:46]
        if r.get('uploader'):
            etiqueta += f" — {r['uploader'][:16]}"
        etiqueta += dur_txt
        draw_text(screen, etiqueta[:72], (rr.x + 8, rr.y + 4), size='sm', color='blanco')

    draw_button(screen, rect_volver, "VOLVER", rect_volver.collidepoint(mouse_pos))
    draw_button(screen, rect_playlist, "VER PLAYLIST", rect_playlist.collidepoint(mouse_pos))
    if 'guardar' in items:   # v4.2.0
        draw_button(screen, rects_opciones()['guardar'], "GUARDAR PARTIDA",
                    rects_opciones()['guardar'].collidepoint(mouse_pos))

    # v3.6.0: resaltado del elemento con foco de teclado
    try:
        item = items[estado['opt_foco']]
        zona = {'importar': rect_input}.get(item) or _r[item]
        if not navegacion.activa(estado):
            pygame.draw.rect(screen, COLORS['rojo'], zona if item == 'volumen' else zona.inflate(10, 10), width=3)
    except Exception as e_foco:
        logger.error(f"Error al dibujar el foco de opciones: {e_foco}")
    return None


def alternar_pantalla_completa(estado: dict) -> bool:
    """v4.7.0: pasa de ventana a pantalla completa (y al revés) y lo guarda en preferencias."""
    nuevo = not bool(estado.get('pantalla_completa'))
    try:
        pygame.display.toggle_fullscreen()
    except Exception as e:
        logger.error(f"No se pudo cambiar a pantalla completa: {e}")
        return bool(estado.get('pantalla_completa'))
    estado['pantalla_completa'] = nuevo
    try:
        from alpha_football import audio
        audio.guardar_preferencias({'pantalla_completa': nuevo})
    except Exception as e:
        logger.debug(f"No se pudo guardar la preferencia de pantalla completa: {e}")
    return nuevo


def alternar_animaciones(estado: dict) -> None:
    """Enciende o apaga el corte de tinta entre pantallas y lo guarda en preferencias."""
    estado['animaciones'] = not estado.get('animaciones', True)
    M.fijar_lectura(quieto=not estado['animaciones'])
    try:
        from alpha_football import audio
        audio.guardar_preferencias({'animaciones': estado['animaciones']})
    except Exception as e:
        logger.debug(f"No se pudo guardar la preferencia de animaciones: {e}")


def _abrir_guardar(estado: dict) -> str:
    """v4.2.0: GUARDAR PARTIDA desde opciones; al terminar (o con ESC) se vuelve a opciones."""
    estado['save_slots_return'] = 'options_screen'
    return 'save_slots_screen'


def _es_url(t: str) -> bool:
    t = (t or "").strip().lower()
    return t.startswith(("http://", "https://", "www.")) or "youtu" in t


def _iniciar_descarga(audio, texto: str) -> None:
    """URL -> descarga directa; nombre -> BUSCA y muestra resultados para elegir (no baja aún)."""
    t = (texto or "").strip()
    if not t or audio is None:
        return
    if _es_url(t):
        audio.descargar_url_async(t)
    else:
        # Busca y muestra opciones; el usuario elige cuál descargar (para no bajar cualquier cosa).
        if hasattr(audio, "buscar_canciones_async"):
            audio.buscar_canciones_async(t)
        else:
            audio.descargar_por_nombre_async(t)


def _leer_portapapeles() -> str:
    """
    Lee el texto del portapapeles del sistema (para Ctrl+V). Resiliente:
    intenta primero Tkinter (fiable en Windows y en la stdlib) y cae a pygame.scrap.
    Devuelve "" si no se puede leer, sin romper la pantalla de opciones.
    """
    # Opción 1: Tkinter — disponible en la librería estándar y estable en Windows.
    try:
        import tkinter
        raiz = tkinter.Tk()
        raiz.withdraw()
        try:
            contenido = raiz.clipboard_get()
        finally:
            raiz.destroy()
        if contenido:
            return str(contenido)
    except Exception as e_tk:
        logger.debug(f"No se pudo leer el portapapeles vía Tkinter: {e_tk}")

    # Opción 2 (fallback): pygame.scrap, que puede no estar inicializado en todos los entornos.
    try:
        import pygame.scrap as scrap
        if not scrap.get_init():
            scrap.init()
        datos = scrap.get(pygame.SCRAP_TEXT)
        if datos:
            return datos.decode("utf-8", errors="ignore").replace("\x00", "")
    except Exception as e_scrap:
        logger.debug(f"No se pudo leer el portapapeles vía pygame.scrap: {e_scrap}")

    return ""


def _persistir(audio, estado: dict) -> None:
    """Guarda el volumen actual en preferencias (fail-soft)."""
    try:
        if audio:
            audio.guardar_preferencias({"volumen": getattr(audio, 'CURRENT_VOLUME', 0.5)})
    except Exception as e:
        logger.debug(f"No se pudo persistir preferencia de volumen: {e}")
