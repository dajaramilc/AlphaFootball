# -*- coding: utf-8 -*-
"""Opciones, parte de la música: buscar o pegar un enlace para agregar canciones (a la izquierda) y la lista de lo que
suena, con las del juego y las del jugador (a la derecha). La abre options_screen.py."""
from __future__ import annotations

import logging
import os

import pygame

from alpha_football import audio
from alpha_football.ui import disco, manga as M, navegacion, rueda

logger = logging.getLogger(__name__)

POR_PAGINA = 7
ALTO_FILA = 68
MS_SEGURO = 4000             # lo que dura la pregunta antes de quitar una canción
R_AGREGAR = pygame.Rect(24, 64, 560, 632)
R_LISTA = pygame.Rect(600, 64, 656, 632)
_carpeta = {'visto': 0, 'archivos': None}


def rects() -> dict:
    a, b = R_AGREGAR, R_LISTA
    return {
        'agregar': a, 'panel_lista': b,
        'input': pygame.Rect(a.x + 24, 150, 380, 52),
        'descargar': pygame.Rect(a.right - 24 - 124, 150, 124, 52),
        'estado': pygame.Rect(a.x + 24, 212, a.width - 48, 30),
        'resultados': pygame.Rect(a.x + 24, 250, a.width - 48, 5 * 66),
        'carpeta': pygame.Rect(a.right - 24 - 176, 628, 176, 48),
        'canciones': pygame.Rect(b.x + 12, 114, b.width - 24, POR_PAGINA * ALTO_FILA),
        'prev': pygame.Rect(b.x + 20, 634, 128, 44),
        'next': pygame.Rect(b.x + 236, 634, 128, 44),
        'recuperar': pygame.Rect(b.right - 20 - 256, 634, 256, 44),
    }


def rects_fila(i: int) -> dict:
    """Los dos botones de la canción `i` de la página."""
    z = rects()['canciones']
    y = z.y + i * ALTO_FILA
    return {'fila': pygame.Rect(z.x, y, z.width, ALTO_FILA - 4),
            'poner': pygame.Rect(z.right - 218, y + 12, 92, 40), 'quitar': pygame.Rect(z.right - 118, y + 12, 108, 40)}


def rect_resultado(i: int) -> pygame.Rect:
    z = rects()['resultados']
    return pygame.Rect(z.x, z.y + i * 66, z.width, 60)


def es_url(t: str) -> bool:
    t = (t or "").strip().lower()
    return t.startswith(("http://", "https://", "www.")) or "youtu" in t


def pedir(texto: str) -> None:
    """Un enlace se baja; un nombre se busca y el jugador elige cuál."""
    t = (texto or "").strip()
    if t:
        (audio.descargar_url_async if es_url(t) else audio.buscar_canciones_async)(t)


def abrir(estado: dict, escribir: bool = False) -> None:
    estado.update(opt_view='playlist', playlist_page=0, opt_input_activo=escribir)
    estado.pop('musica_quitar', None)
    _carpeta['archivos'] = None


def _revisar_carpeta() -> None:
    """Si el jugador copió o borró archivos con la pantalla abierta, la lista se entera."""
    ahora = pygame.time.get_ticks()
    if _carpeta['archivos'] is not None and ahora - _carpeta['visto'] < 1500:
        return
    try:
        archivos = sorted(os.listdir(audio.MUSIC_DIR))
    except OSError:
        archivos = []
    if archivos != _carpeta['archivos']:
        audio._actualizar_playlist()
        audio.start_music()
        _carpeta['lista'] = None
    _carpeta.update(visto=ahora, archivos=archivos)


def _canciones() -> list:
    """audio.canciones() leyendo los títulos solo cuando la lista cambia."""
    if _carpeta.get('lista') is None or _carpeta.get('de') is not audio.PLAYLIST:
        _carpeta.update(lista=audio.canciones(), de=audio.PLAYLIST)
    return _carpeta['lista']


def _porque_quitar(estado: dict) -> str:
    """La canción que espera el segundo toque, o ''."""
    ruta, hasta = estado.get('musica_quitar') or ('', 0)
    return ruta if pygame.time.get_ticks() < hasta else ''


def render(screen, estado: dict, eventos: list, mouse: tuple, leer_portapapeles) -> None:
    """Atiende y dibuja. Al volver deja estado['opt_view'] = 'main'."""
    r = rects()
    _revisar_carpeta()
    lista = _canciones()
    paginas = max(1, (len(lista) + POR_PAGINA - 1) // POR_PAGINA)
    pagina = max(0, min(int(estado.get('playlist_page', 0) or 0), paginas - 1))
    resultados = audio.resultados_busqueda()[:5]
    faltan = len(audio.originales(todas=True)) - sum(c['original'] for c in lista)

    def enviar():
        pedir(estado['opt_url'])
        estado['opt_url'] = ""

    for ev in eventos:
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            estado['opt_input_activo'] = r['input'].collidepoint(ev.pos)
            por_quitar = _porque_quitar(estado)
            estado.pop('musica_quitar', None)
            elegido = next((x for i, x in enumerate(resultados) if rect_resultado(i).collidepoint(ev.pos)), None)
            if M.R_VOLVER.collidepoint(ev.pos):
                estado['opt_view'] = 'main'
            elif elegido is not None:
                audio.descargar_url_async(elegido['url'])
                audio.limpiar_busqueda()
                estado['opt_url'] = ""
            elif r['descargar'].collidepoint(ev.pos):
                enviar()
            elif r['carpeta'].collidepoint(ev.pos):
                from alpha_football.ui import musica_overlay
                musica_overlay._abrir_carpeta(audio.MUSIC_DIR)
            elif faltan and r['recuperar'].collidepoint(ev.pos):
                audio.recuperar_originales()
            elif paginas > 1 and r['prev'].collidepoint(ev.pos):
                pagina = max(0, pagina - 1)
            elif paginas > 1 and r['next'].collidepoint(ev.pos):
                pagina = min(paginas - 1, pagina + 1)
            else:
                for i, c in enumerate(lista[pagina * POR_PAGINA:(pagina + 1) * POR_PAGINA]):
                    f = rects_fila(i)
                    if f['poner'].collidepoint(ev.pos):
                        audio.poner_pista(c['ruta'])
                    elif f['quitar'].collidepoint(ev.pos):
                        if por_quitar == c['ruta']:
                            audio.eliminar_pista(c['ruta'])
                        else:
                            estado['musica_quitar'] = (c['ruta'], pygame.time.get_ticks() + MS_SEGURO)
        elif ev.type == pygame.KEYDOWN and estado['opt_input_activo']:
            if ev.mod & pygame.KMOD_CTRL and ev.key == pygame.K_v:
                pegado = (leer_portapapeles() or "").replace("\n", "").replace("\r", "").strip()
                estado['opt_url'] = (estado['opt_url'] + pegado)[:200]
            elif ev.key == pygame.K_BACKSPACE:
                estado['opt_url'] = estado['opt_url'][:-1]
            elif ev.key == pygame.K_ESCAPE:
                estado['opt_input_activo'] = False
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                enviar()
            elif ev.unicode and ev.unicode.isprintable() and len(estado['opt_url']) < 200:
                estado['opt_url'] += ev.unicode
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                estado['opt_view'] = 'main'
            elif navegacion.activa(estado) and ev.key in navegacion.FLECHAS:
                continue
            elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                pagina = max(0, min(paginas - 1, pagina + (1 if ev.key == pygame.K_RIGHT else -1)))
    lista = _canciones()                                       # pudo cambiar con lo que se acaba de pulsar
    paginas = max(1, (len(lista) + POR_PAGINA - 1) // POR_PAGINA)
    estado['playlist_page'] = pagina = min(pagina, paginas - 1)
    faltan = len(audio.originales(todas=True)) - sum(c['original'] for c in lista)
    rueda.zona(R_LISTA, pagina, 1, paginas, lambda n: estado.__setitem__('playlist_page', n), paso=1)

    M.papel(screen)
    M.cabecera(screen, "Mi música", mouse, "Enter elegir · Esc volver")
    _dibujar_agregar(screen, estado, r, resultados, mouse)
    _dibujar_lista(screen, estado, r, lista, pagina, paginas, faltan, mouse)


def _dibujar_agregar(screen, estado: dict, r: dict, resultados: list, mouse: tuple) -> None:
    a, t = R_AGREGAR, pygame.time.get_ticks() / 1000
    M.vineta(screen, a)
    M.titulo_bloque(screen, a, "Agregar música", "", 40)
    M.texto(screen, "Escribe el nombre de una canción o pega su enlace.", (a.x + 24, 128), 18, 'negrita', ancla='midleft')
    navegacion.registrar(r['input'], 'CANCIÓN O ENLACE', campo='texto', ok_enter=True)
    M.campo(screen, r['input'], estado['opt_url'], estado['opt_input_activo'], "Ej.: himno de la hinchada", registrar=False)
    M.boton(screen, r['descargar'], "BAJAR" if es_url(estado['opt_url']) else "BUSCAR", r['descargar'].collidepoint(mouse),
            principal=True)

    buscando, bajando = audio.estado_busqueda(), audio.estado_descarga()
    trabaja = buscando.get('activo') or bajando.get('activo')
    mensaje = (buscando.get('mensaje') if buscando.get('activo') or resultados else '') or bajando.get('mensaje') or \
        buscando.get('mensaje') or ''
    if mensaje:
        z = r['estado']
        if trabaja:
            disco.ecualizador(screen, (z.x, z.y + 4, 26, 20), t, 4, M.ROJO)
        mal = any(p in mensaje for p in ('Falló', 'Instala', 'Sin ', 'No se'))
        M.texto(screen, mensaje, (z.x + (36 if trabaja else 0), z.centery), 18, 'negrita', M.ROJO if mal else M.TINTA,
                'midleft', z.width - 36)
    for i, x in enumerate(resultados):
        q = rect_resultado(i)
        navegacion.registrar(q, 'RESULTADO')
        encima = q.collidepoint(mouse)
        pygame.draw.rect(screen, M.TINTA if encima else M.PAPEL, q)
        pygame.draw.rect(screen, M.TINTA, q, 2)
        uno, dos = (M.PAPEL, M.GRIS_CLARO) if encima else (M.TINTA, M.GRIS)
        disco.vinilo(screen, (q.x + 34, q.centery), 44, t, gira=encima)
        M.texto(screen, x.get('title', ''), (q.x + 66, q.y + 20), 18, 'negrita', uno, 'midleft', q.width - 160)
        M.texto(screen, x.get('uploader') or "", (q.x + 66, q.y + 42), 16, 'texto', dos, 'midleft', q.width - 160)
        dur = x.get('duration')
        if isinstance(dur, (int, float)) and dur:
            M.texto(screen, f"{int(dur) // 60}:{int(dur) % 60:02d}", (q.right - 14, q.centery), 19, 'negrita', uno, 'midright')
    if not resultados:
        c = (a.centerx, 380)
        M.velocidad(screen, (a.x + 3, 250, a.width - 6, 330), (c[0] - a.x - 3, 130), 7, 18, M.TONO, .5)
        disco.vinilo(screen, c, 170, t, gira=bool(trabaja))
        falta = audio.falta_para_descargar()
        M.texto(screen, "Tu canción va aquí" if not falta else "Falta un paso", (a.centerx, 496), 34, 'titulo', ancla='center')
        M.parrafo(screen, falta or "Los resultados salen en esta parte: eliges uno y se baja solo.",
                  (a.x + 70, 520, a.width - 140, 60), 18, color=M.GRIS)
    pygame.draw.line(screen, M.TINTA, (a.x, 610), (a.right - 1, 610), 2)
    M.texto(screen, "¿Ya tienes los archivos?", (a.x + 24, 638), 19, 'negrita', ancla='midleft')
    M.texto(screen, "Cópialos en la carpeta: MP3, OGG, WAV o M4A.", (a.x + 24, 664), 16, color=M.GRIS, ancla='midleft', ancho=320)
    M.boton(screen, r['carpeta'], "ABRIR CARPETA", r['carpeta'].collidepoint(mouse))


def _dibujar_lista(screen, estado: dict, r: dict, lista: list, pagina: int, paginas: int, faltan: int, mouse: tuple) -> None:
    b, t = R_LISTA, pygame.time.get_ticks() / 1000
    M.vineta(screen, b)
    M.titulo_bloque(screen, b, "Lo que suena", f"{len(lista)} {'canción' if len(lista) == 1 else 'canciones'}", 40)
    if not lista:
        M.vacio(screen, (b.x, 130, b.width, 440), 'disco', "Silencio de velorio.",
                "Agrega una canción a la izquierda o recupera las del juego.")
    actual, por_quitar = audio.pista_actual(), _porque_quitar(estado)
    for i, c in enumerate(lista[pagina * POR_PAGINA:(pagina + 1) * POR_PAGINA]):
        f = rects_fila(i)
        z, suena = f['fila'], c['ruta'] == actual
        uno, dos = M.franja(screen, z, i, suena)
        if suena:
            disco.ecualizador(screen, (z.x + 20, z.y + 16, 34, 32), t, 5, M.PAPEL, audio.CURRENT_VOLUME > 0)
        else:
            disco.vinilo(screen, (z.x + 37, z.centery), 44, gira=False)
        ancho = f['poner'].x - z.x - 84
        M.texto(screen, c['titulo'], (z.x + 72, z.y + 22), 20, 'negrita', uno, 'midleft', ancho)
        de = (f"Del juego, por {c['artista']}" if c['artista'] else "Del juego") if c['original'] else "Tuya"
        M.texto(screen, f"Sonando. {de}" if suena else de, (z.x + 72, z.y + 46), 16, 'texto', dos, 'midleft', ancho)
        if not suena:
            M.boton(screen, f['poner'], "PONER", f['poner'].collidepoint(mouse), px=17)
        seguro = por_quitar == c['ruta']
        M.boton(screen, f['quitar'], "¿SEGURO?" if seguro else "QUITAR", f['quitar'].collidepoint(mouse), principal=seguro, px=17)
    if paginas > 1:
        M.boton(screen, r['prev'], "ANTERIOR", r['prev'].collidepoint(mouse), pagina > 0, px=17)
        M.boton(screen, r['next'], "SIGUIENTE", r['next'].collidepoint(mouse), pagina < paginas - 1, px=17)
        M.texto(screen, f"{pagina + 1} de {paginas}", ((r['prev'].right + r['next'].x) // 2, r['prev'].centery), 18, 'negrita',
                ancla='center')
    if faltan:
        M.boton(screen, r['recuperar'], "RECUPERAR LAS DEL JUEGO", r['recuperar'].collidepoint(mouse), px=17)
    elif paginas == 1 and lista:
        M.texto(screen, "Quitar una tuya borra el archivo. Las del juego se pueden recuperar.", (b.x + 20, 656), 16,
                color=M.GRIS, ancla='midleft', ancho=b.width - 40)
