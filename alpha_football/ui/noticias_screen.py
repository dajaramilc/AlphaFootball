# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Noticias (v0.4.23.0). OFICINA > NOTICIAS.
La portada de El Balonazo clavada en el corcho: la noticia elegida con su titular a todo lo ancho, la foto y el cuerpo al lado
(si el cuerpo es una lista larga, la foto se encoge y la lista va debajo). A la derecha, los recortes: las vigentes, primero las
más recientes y dentro del mismo día las más importantes. Arriba, la barra de secciones del juego.
Al elegir una noticia se marca leída. Si trae `accion` ({'pantalla', 'texto'}) hay un botón que navega allí.
v0.4.27.0: si la noticia trata de jugadores hay un botón VER FICHA (Enter): abre su ficha en un overlay
(`ui/ficha_jugador.dibujar_ficha`; ← → pasan de un jugador a otro cuando son varios). El cuerpo admite negrita
('**Nombre**') y baja la letra / aprieta las líneas en blanco para que las listas largas quepan.
Teclado: ↑ ↓ elegir · RePág AvPág saltar 10 · Inicio / Fin · Enter ver ficha o ir al botón · V ficha · Esc volver.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

import pygame

from alpha_football import noticias as N
from alpha_football.paises import PAISES
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, noticias_visual as V, oficina_comun as O
from alpha_football.ui.theme import draw_button, get_font

logger = logging.getLogger(__name__)

DIARIO = "El Balonazo"                                 # el mismo de las láminas
R_DETALLE = pygame.Rect(20, 66, 812, 626)
R_LISTA = pygame.Rect(856, 66, 404, 626)
RELLENO = (222, 213, 194)                              # los renglones sin letra de todo diario dibujado
ALTO_CABEZAL = 62                                      # el nombre del diario y la fecha
R_TITULAR = pygame.Rect(44, R_DETALLE.y + ALTO_CABEZAL + 10, 764, 116)
R_FOTO = pygame.Rect(44, R_TITULAR.bottom + 12, 520, 325)              # la portada normal: foto entera y texto al lado
R_FOTO_LISTA = pygame.Rect(44, R_DETALLE.y + ALTO_CABEZAL + 12, 208, 130)          # con una lista larga debajo
R_TEXTO = pygame.Rect(44, R_FOTO_LISTA.bottom + 10, 560, 692 - R_FOTO_LISTA.bottom - 22)
R_CLUBES = pygame.Rect(44, R_FOTO_LISTA.bottom + 16, 764, R_DETALLE.bottom - R_FOTO_LISTA.bottom - 36)      # campeones, descensos
ALTO_FECHA = 0                      # la fecha va en el cabezal
RENGLONES_PROSA = 2                 # hasta aquí el cuerpo es prosa, no una tabla
R_ACCION = pygame.Rect(624, 634, 184, 42)
R_OVERLAY_FICHA = pygame.Rect(30, 24, 1220, 664)       # la ficha grande de un jugador de la noticia
ALTO_CABECERA = 42
ALTO_FILA = 88
FILAS_VISIBLES = 6
ANCHO_MINI = 130                                       # la foto de cada recorte: entera, sin cortar
AVISO_MS = 3000
_LIGA_DE = {p['nombre']: p['liga_id'] for p in PAISES}         # país -> su liga (para la bandera)


def _volver() -> pygame.Rect:
    return pygame.Rect(R_LISTA.right - 144, R_LISTA.bottom - 42, 144, 40)


def tiene_jugadores(n: Optional[dict]) -> bool:
    """v0.4.27.0: la noticia trata de al menos un jugador (guarda sus ids)."""
    return bool(n and n.get('jugadores_ids'))


def rect_ver_ficha(n: Optional[dict] = None) -> pygame.Rect:
    """v0.4.27.0: el botón VER FICHA ocupa el sitio del botón de acción; si la noticia trae los dos, va encima."""
    if n and n.get('accion'):
        return pygame.Rect(R_ACCION.x, R_ACCION.y - 50, R_ACCION.width, R_ACCION.height)
    return pygame.Rect(R_ACCION)


def rects_overlay_ficha() -> dict:
    """v0.4.27.0: botones del overlay de la ficha: favoritos, jugador anterior / siguiente y cerrar."""
    r = R_OVERLAY_FICHA
    y = r.bottom - 58
    return {'favorito': pygame.Rect(r.x + 18, y, 300, 44), 'anterior': pygame.Rect(r.right - 368, y, 70, 44),
            'cerrar': pygame.Rect(r.right - 288, y, 190, 44), 'siguiente': pygame.Rect(r.right - 88, y, 70, 44)}


def abrir_ficha(estado: dict, noticia: Optional[dict]) -> bool:
    """v0.4.27.0: abre el overlay con la ficha del primer jugador de la noticia que todavía existe. False (con un
    aviso breve) si ninguno sigue en el juego."""
    if not tiene_jugadores(noticia):
        return False
    try:
        refs = N.jugadores_de(estado, noticia)
    except Exception as e:
        logger.error(f"noticias_screen: no se pudo buscar a los jugadores de la noticia: {e}", exc_info=True)
        refs = []
    if not refs:
        estado['noticias_aviso'] = ("Ese jugador ya no está en el juego.", pygame.time.get_ticks() + AVISO_MS)
        return False
    estado['_noticias_ficha'] = {'refs': refs, 'idx': 0}
    return True


def _dibujar_overlay_ficha(screen, estado: dict, mouse_pos) -> None:
    """v0.4.27.0: velo oscuro, la ficha del jugador y los botones ← CERRAR →."""
    datos = estado.get('_noticias_ficha') or {}
    refs = datos.get('refs') or []
    if not refs:
        return
    idx = max(0, min(int(datos.get('idx', 0) or 0), len(refs) - 1))
    jugador, club = refs[idx]
    M.velo(screen)
    try:
        from alpha_football.ui.ficha_jugador import dibujar_ficha, dibujar_recuadro
        dibujar_ficha(screen, R_OVERLAY_FICHA, jugador, club=club, libre=56)
        dibujar_recuadro(screen)
    except Exception as e:
        logger.error(f"noticias_screen: no se pudo dibujar la ficha: {e}", exc_info=True)
    rs = rects_overlay_ficha()
    from alpha_football.ui import ficha_jugador as FJ
    FJ.dibujar_boton_favorito(screen, rs['favorito'], estado, jugador, mouse_pos)      # AGREGAR / QUITAR DE FAVORITOS
    aviso = datos.get('msg')
    pistas = ([f"Jugador {idx + 1} de {len(refs)}", "← → cambiar"] if len(refs) > 1 else []) \
        + (["F favorito"] if FJ.puede_ser_favorito(estado, jugador) else [])
    if aviso and pygame.time.get_ticks() < aviso[1]:
        M.texto(screen, aviso[0], (rs['favorito'].right + 20, rs['cerrar'].centery), 18, 'negrita', ancla='midleft', ancho=500)
    elif pistas:
        M.texto(screen, ", ".join(pistas), (rs['favorito'].right + 20, rs['cerrar'].centery), 17, color=M.GRIS, ancla='midleft',
                ancho=500)
    if len(refs) > 1:
        draw_button(screen, rs['anterior'], "←", rs['anterior'].collidepoint(mouse_pos))
        draw_button(screen, rs['siguiente'], "→", rs['siguiente'].collidepoint(mouse_pos))
    draw_button(screen, rs['cerrar'], "CERRAR (Esc)", rs['cerrar'].collidepoint(mouse_pos))


def _favorito_del_overlay(estado: dict, datos: dict, idx: int) -> None:
    """v0.4.27.0: F / clic en el botón: agrega o quita de favoritos al jugador que muestra la ficha (sin duplicar;
    los de tu plantilla no se siguen) y deja el aviso en la ventana unos segundos."""
    refs = datos.get('refs') or []
    if not refs:
        return
    from alpha_football.ui import ficha_jugador as FJ
    texto = FJ.alternar_favorito(estado, refs[max(0, min(idx, len(refs) - 1))][0])
    if texto:
        datos['msg'] = (texto, pygame.time.get_ticks() + AVISO_MS)


def _manejar_overlay_ficha(estado: dict, tecla=None, click=None) -> None:
    """v0.4.27.0: el overlay de la ficha se come las teclas y los clics: Esc / Enter / clic fuera lo cierran."""
    datos = estado.get('_noticias_ficha') or {}
    n = len(datos.get('refs') or [])
    idx = int(datos.get('idx', 0) or 0)
    rs = rects_overlay_ficha()
    cerrar = False
    if tecla is not None:
        if tecla in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            cerrar = True
        elif tecla in (pygame.K_LEFT, pygame.K_UP) and n > 1:
            idx = (idx - 1) % n
        elif tecla in (pygame.K_RIGHT, pygame.K_DOWN) and n > 1:
            idx = (idx + 1) % n
        elif tecla == pygame.K_f:
            _favorito_del_overlay(estado, datos, idx)
    elif click is not None:
        if n > 1 and rs['anterior'].collidepoint(click):
            idx = (idx - 1) % n
        elif n > 1 and rs['siguiente'].collidepoint(click):
            idx = (idx + 1) % n
        elif rs['favorito'].collidepoint(click):
            _favorito_del_overlay(estado, datos, idx)
        elif rs['cerrar'].collidepoint(click) or not R_OVERLAY_FICHA.collidepoint(click):
            cerrar = True
    if cerrar:
        estado.pop('_noticias_ficha', None)
    else:
        datos['idx'] = idx


def rect_fila(i: int) -> pygame.Rect:
    """Fila visible i de la lista."""
    return pygame.Rect(R_LISTA.x, R_LISTA.y + ALTO_CABECERA + 2 + i * ALTO_FILA, R_LISTA.width - 14, ALTO_FILA - 7)


def abrir(estado: dict, noticia_id=None) -> str:
    """Abre la pantalla; con `noticia_id` esa noticia queda elegida (y leída)."""
    if noticia_id is not None:
        estado['noticias_sel_id'] = noticia_id
    estado.pop('_noticias_activas', None)
    estado.pop('_noticias_ficha', None)
    return 'noticias_screen'


def _activas(estado: dict) -> list:
    """Las noticias vigentes, recalculadas solo cuando cambia la lista (recorrer el calendario cuesta)."""
    lista = N.lista(estado)
    clave = (len(lista), lista[0]['id'] if lista else None)
    cache = estado.get('_noticias_activas')
    if not cache or cache[0] != clave:
        cache = (clave, N.activas(estado))
        estado['_noticias_activas'] = cache
    return cache[1]


def _a_la_vista(estado: dict, sel: int, total: int) -> None:
    desde = int(estado.get('noticias_scroll', 0) or 0)
    if sel < desde:
        desde = sel
    elif sel >= desde + FILAS_VISIBLES:
        desde = sel - FILAS_VISIBLES + 1
    estado['noticias_scroll'] = max(0, min(desde, max(0, total - FILAS_VISIBLES)))


def _dibujar_lista(screen, estado: dict, lista: list, sel: int, mouse_pos) -> None:
    """Los recortes clavados, uno debajo de otro."""
    mundo.cinta(screen, "Más recortes", R_LISTA.x, R_LISTA.y, M.TINTA, 28)
    nuevas = sum(1 for n in lista if not n.get('leida'))
    if lista:
        M.texto(screen, f"{nuevas} sin leer" if nuevas else "todo leído", (R_LISTA.right - 14, R_LISTA.y + 20), 19, 'negrita', M.TINTA, 'midright')
    draw_button(screen, _volver(), "VOLVER", _volver().collidepoint(mouse_pos))
    if not lista:
        for i, t in enumerate(("Aquí se pega el fichaje del año", "Aquí, tu primera goleada", "Aquí, la rueda de prensa que te arrepentirás de dar",
                               "Y aquí, el que te quiere ver despedido")):
            q = O.hueco(screen, (R_LISTA.x, R_LISTA.y + 50 + i * 130, R_LISTA.width, 116))
            O.chincheta(screen, q.centerx, q.y + 4, O.SOMBRA)
            O.renglones(screen, t, q.x + 24, q.y + 34, q.width - 48, 22)
        return
    desde = int(estado.get('noticias_scroll', 0) or 0)
    for fila, n in enumerate(lista[desde:desde + FILAS_VISIBLES]):
        r, elegida = rect_fila(fila), desde + fila == sel
        O.tira(screen, r, elegida, r.collidepoint(mouse_pos), O.HUESO if n.get('leida') else O.CREMA, 0)
        screen.blit(V.foto(n, ANCHO_MINI, r.height), r.topleft)
        x = r.x + ANCHO_MINI + 12
        M.texto(screen, N.etiqueta(n).capitalize(), (x, r.y + 14), 16, 'negrita', M.ROJO, 'midleft', 120, 14)
        M.texto(screen, N.fecha_texto(n, largo=False), (r.right - (30 if not n.get('leida') else 12), r.y + 14), 16, 'texto', O.CAFE, 'midright', 100, 14)
        O.titular(screen, N.sin_marcas(n.get('titular')), (x, r.y + 25, r.right - x - 8, r.height - 28), 24, 3)
        if not n.get('leida'):
            pygame.draw.circle(screen, M.ROJO, (r.right - 15, r.y + 14), 7)
    M.deslizador(screen, (R_LISTA.right - 7, rect_fila(0).y, 6, FILAS_VISIBLES * ALTO_FILA - 7), desde, FILAS_VISIBLES,
                 len(lista), R_LISTA, lambda n: estado.__setitem__('noticias_scroll', n))
    M.texto(screen, f"{desde + 1} a {min(len(lista), desde + FILAS_VISIBLES)} de {len(lista)}", (R_LISTA.x + 4, _volver().centery), 18,
            'negrita', ancla='midleft')


def _cuerpo_ajustado(cuerpo, ancho: int, disponible: int) -> tuple:
    """v0.4.27.0: (tamaño de letra, líneas, alto de una línea en blanco) para que el cuerpo quepa en `disponible`
    px de alto. Prueba 'sm', 'xs' y 'xs' con las líneas en blanco a la mitad: se queda con la primera donde todo
    cabe sin partir ningún renglón; si en ninguna, con la primera donde cabe aunque parta renglones; y si ni así,
    recorta con "…". (Antes: solo 'sm' → 'xs', con las líneas en blanco a altura completa.)"""
    if len(str(cuerpo or '').splitlines()) <= RENGLONES_PROSA:          # prosa corta: letra cómoda aunque parta renglones
        for tam in ('md', 'sm'):
            f = get_font(tam)
            lineas = V.envolver(cuerpo, f, ancho, 10 ** 4)
            if len(lineas) * f.get_linesize() <= disponible:
                return tam, lineas, f.get_linesize()
    primera = None
    for tam, mitad in (('sm', False), ('xs', False), ('xs', True)):
        f = get_font(tam)
        paso = f.get_linesize()
        blanco = max(1, paso // 2) if mitad else paso
        lineas = V.envolver(cuerpo, f, ancho, 10 ** 4)
        propias = len(V.envolver(cuerpo, f, 10 ** 6, 10 ** 4))        # renglones del texto sin partir ninguno
        alto = sum(paso if ln else blanco for ln in lineas)
        if alto <= disponible:
            if len(lineas) == propias:
                return tam, lineas, blanco
            if primera is None:
                primera = (tam, lineas, blanco)
    if primera is not None:
        return primera
    f = get_font('xs')
    paso, blanco = f.get_linesize(), max(1, f.get_linesize() // 2)
    lineas, alto, quedan = V.envolver(cuerpo, f, ancho, 10 ** 4), 0, []
    for ln in lineas:
        alto += paso if ln else blanco
        if alto > disponible:
            break
        quedan.append(ln)
    if quedan and len(quedan) < len(lineas):
        quedan[-1] = V._con_elipsis(quedan[-1], f, ancho) if quedan[-1] else "…"
    return 'xs', quedan or lineas[:1], blanco


def clubes_de(n: Optional[dict]) -> Optional[tuple]:
    """(entrada, [(club, país)]) si la noticia es la de los campeones de liga o la de los que descienden. Sale del cuerpo,
    así también se ven bien las que ya estaban guardadas."""
    entrada, _sep, resto = str((n or {}).get('cuerpo') or '').partition('\n\n')
    patron = {'campeon': r'(?P<pais>[^:]+): (?P<club>.+)', 'descenso': r'(?P<club>.+) \((?P<pais>[^()]+)\)'}.get((n or {}).get('tipo'))
    filas = [re.fullmatch(patron, ln.strip()) for ln in resto.splitlines() if ln.strip()] if patron else []
    if not 0 < len(filas) <= 8 or n.get('accion') or n.get('jugadores_ids') or not all(filas) or not all(f['pais'] in _LIGA_DE for f in filas):
        return None
    return entrada.rstrip(':'), [(f['club'], f['pais']) for f in filas]


def _dibujar_clubes(screen, estado: dict, entrada: str, clubes: list, baja: bool) -> None:
    """Un recuadro por club: su escudo, su nombre en grande y la bandera de su país."""
    from alpha_football.ui import torneo, trofeos
    r = R_CLUBES
    M.texto(screen, entrada, (r.x, r.y + 12), 20, 'negrita', O.CAFE, 'midleft', r.width)
    columnas = 2 if len(clubes) > 1 else 1
    filas, aire = -(-len(clubes) // columnas), 12
    ancho = (r.width - aire * (columnas - 1)) // columnas
    alto = min(150, (r.height - 34 - aire * (filas - 1)) // filas)
    for i, (club, pais) in enumerate(clubes):
        q = pygame.Rect(r.x + (i % columnas) * (ancho + aire), r.y + 34 + (i // columnas) * (alto + aire), ancho, alto)
        if i == len(clubes) - 1 and i % columnas == 0:
            q.width = r.width                                            # el último, sin pareja, ocupa el renglón
        pygame.draw.rect(screen, M.PAPEL, q)
        pygame.draw.rect(screen, M.TINTA, q, 3)
        pygame.draw.rect(screen, M.ROJO if baja else M.TINTA, (q.x, q.y, 8, q.height))
        lado = min(92, alto - 18)
        torneo.escudo(screen, torneo.club(estado, club), (q.x + 22 + lado // 2, q.centery), lado)
        x, b = q.x + 36 + lado, pygame.Rect(0, 0, 33, 22)
        b.bottomleft = (x, q.bottom - 12)
        O.titular(screen, club, (x, q.y + 8, q.right - x - 12, b.y - q.y - 12), 36, 2)
        trofeos.bandera(screen, _LIGA_DE[pais], b)
        M.texto(screen, pais, (b.right + 10, b.centery + 1), 18, 'negrita', O.CAFE, 'midleft', q.right - b.right - 20)


def _es_lista(n: dict) -> bool:
    """El cuerpo no cabe al lado de la foto grande: va debajo, con la foto chica."""
    return len(str(n.get('cuerpo') or '').splitlines()) > RENGLONES_PROSA or len(_columna(n)[0]) * _columna(n)[1] > _alto_columna(n)


def _alto_columna(n: dict) -> int:
    botones = 50 * (bool(tiene_jugadores(n)) + bool(n.get('accion')))
    return R_DETALLE.bottom - R_FOTO.y - 14 - botones


def _columna(n: dict) -> tuple:
    """(renglones, paso) del cuerpo en la columna de al lado de la foto."""
    f = get_font('sm')
    return V.envolver(n.get('cuerpo'), f, R_DETALLE.right - R_FOTO.right - 44, 10 ** 4), f.get_linesize()


def rect_foto(n: Optional[dict]) -> pygame.Rect:
    """Dónde está la foto de la portada (con jugador, abre su ficha)."""
    return pygame.Rect(R_FOTO_LISTA if n and _es_lista(n) else R_FOTO)


def _cabezal(screen, fecha: str) -> None:
    r = R_DETALLE
    M.texto(screen, DIARIO, (r.x + 24, r.y + 35), 54, 'titulo', M.TINTA, 'midleft')
    M.texto(screen, fecha, (r.right - 24, r.y + 27), 18, 'negrita', M.TINTA, 'midright', 300)
    M.texto(screen, "Se lee en el baño y se comenta en la tribuna", (r.right - 24, r.y + 48), 16, 'texto', O.CAFE, 'midright', 400)
    pygame.draw.rect(screen, M.TINTA, (r.x + 24, r.y + ALTO_CABEZAL, r.width - 48, 4))


def _dibujar_detalle(screen, estado: dict, n: Optional[dict], mouse_pos) -> None:
    O.torcida(screen, R_DETALLE.inflate(-14, -10), O.HUESO, -6)
    mundo.hoja(screen, O.SECCION, R_DETALLE, O.CREMA)
    if not n:
        _portada_vacia(screen, estado, mouse_pos)
        return
    _cabezal(screen, N.fecha_texto(n))
    ficha, accion, foto = tiene_jugadores(n), n.get('accion'), rect_foto(n)
    k = MC.entrada(estado, 'portada', n.get('id'), 220)
    antes = screen.get_clip()
    screen.set_clip(foto.clip(antes))
    screen.blit(V.foto(n, *foto.size), foto.move(round((1 - k) * 40), 0))
    screen.set_clip(antes)
    if ficha and foto.collidepoint(mouse_pos):
        pygame.draw.rect(screen, M.ROJO, foto, 5)
    if _es_lista(n):
        O.titular(screen, N.sin_marcas(n.get('titular')), (foto.right + 22, foto.y, R_DETALLE.right - foto.right - 46, foto.height), 46, 3)
        clubes = clubes_de(n)
        if clubes:
            _dibujar_clubes(screen, estado, *clubes, baja=n.get('tipo') == 'descenso')
        tam, lineas, hueco = _cuerpo_ajustado('' if clubes else n.get('cuerpo'), R_TEXTO.width, R_TEXTO.height - ALTO_FECHA)
        x, y, paso = R_TEXTO.x, R_TEXTO.y, get_font(tam).get_linesize()
        for ln in lineas:
            plano = N.sin_marcas(ln)
            es_seccion = N.NEGRITA not in ln and 0 < len(plano) <= 16 and plano.isupper()   # PORTERO, DEFENSAS...
            V.dibujar_linea(screen, f"{N.NEGRITA}{plano}{N.NEGRITA}" if es_seccion else ln, (x, y), size=tam)
            y += paso if ln else hueco
    else:
        O.titular(screen, N.sin_marcas(n.get('titular')), R_TITULAR, 62, 2)
        lineas, paso = _columna(n)
        x, y, tam = foto.right + 22, foto.y - 4, 'sm'
        grande = V.envolver(n.get('cuerpo'), get_font('md'), R_DETALLE.right - x - 22, 10 ** 4)
        if len(grande) * get_font('md').get_linesize() <= _alto_columna(n) - 40:
            lineas, paso, tam = grande, get_font('md').get_linesize(), 'md'
        for ln in lineas:
            V.dibujar_linea(screen, ln, (x, y), size=tam)
            y += paso
        # al pie de la foto, de qué va y las columnas de relleno de todo diario
        tope = min(R_DETALLE.bottom - 16, _alto_columna(n) + R_FOTO.y - 10)
        for i, yy in enumerate(range(y + 18, tope, 13)):
            pygame.draw.line(screen, RELLENO, (x, yy), (R_DETALLE.right - 24 - (i % 7 == 6) * 70, yy), 4)
        M.etiqueta(screen, N.etiqueta(n), (foto.x, foto.bottom + 14), 17)
        for i in range(3):
            for c in range(2):
                pygame.draw.line(screen, RELLENO, (foto.x + c * 268, foto.bottom + 56 + i * 13),
                                 (foto.x + c * 268 + 252 - (i == 2) * 90, foto.bottom + 56 + i * 13), 4)
    if ficha:
        r_f = rect_ver_ficha(n)
        M.boton(screen, r_f, "Ver ficha (Enter)", r_f.collidepoint(mouse_pos), px=18)
    if accion:
        M.boton(screen, R_ACCION, str(accion.get('texto') or "Abrir"), R_ACCION.collidepoint(mouse_pos), principal=True, px=18)


def _portada_vacia(screen, estado: dict, mouse_pos) -> None:
    """Sin noticias, el diario sale igual: contigo en portada y sin nada que contar."""
    from alpha_football.ui import laminas as L
    _cabezal(screen, "Edición de hoy")
    M.texto(screen, "Hoy nadie ha metido la pata", (R_TITULAR.x, R_TITULAR.centery), 74, 'titulo', M.TINTA, 'midleft', R_TITULAR.width, 40)
    dt = L.dt_de(estado)
    from alpha_football.ui import escenas_menu as E
    E.poner(screen, R_FOTO, ('portada_vacia', *dt.clave, getattr(estado.get('mi_equipo'), 'nombre', '')), lambda c: L.sala_de_prensa(c, [(dt, 0)], getattr(estado.get('mi_equipo'), 'nombre', '')), M.TONO,
            MC.quieto(estado))
    x = R_FOTO.right + 22
    M.parrafo(screen, "El técnico llegó, saludó y no dijo nada raro. La redacción está desolada. Las noticias salen con cada jornada y "
                      "caducan a las tres.", (x, R_FOTO.y - 2, R_DETALLE.right - x - 20, 300), 21)
    M.etiqueta(screen, "SIN NOVEDAD", (R_FOTO.x, R_FOTO.bottom + 14), 17)
    M.boton(screen, R_ACCION, "Ir al calendario", R_ACCION.collidepoint(mouse_pos), principal=True, px=18)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        lista = _activas(estado)
        total = len(lista)
        sel = int(estado.get('noticias_sel', 0) or 0)
        objetivo = estado.pop('noticias_sel_id', None)
        if objetivo is not None:
            sel = next((i for i, n in enumerate(lista) if n.get('id') == objetivo), sel)
        mouse_pos = pygame.mouse.get_pos()
        click = None
        rueda = 0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if estado.get('_noticias_ficha') and ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                # v0.4.27.0: con la ficha abierta, ella se queda con las teclas y los clics
                if ev.type == pygame.KEYDOWN:
                    _manejar_overlay_ficha(estado, tecla=ev.key)
                elif ev.button == 1:
                    _manejar_overlay_ficha(estado, click=ev.pos)
                continue
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key == pygame.K_UP:
                    sel -= 1
                elif ev.key == pygame.K_DOWN:
                    sel += 1
                elif ev.key == pygame.K_v and total:
                    abrir_ficha(estado, lista[max(0, min(sel, total - 1))])
                elif ev.key == pygame.K_PAGEUP:
                    sel -= 10
                elif ev.key == pygame.K_PAGEDOWN:
                    sel += 10
                elif ev.key == pygame.K_HOME:
                    sel = 0
                elif ev.key == pygame.K_END:
                    sel = total - 1
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if not total:
                        return 'calendario_screen'
                    elegida = lista[max(0, min(sel, total - 1))] if total else None
                    if abrir_ficha(estado, elegida):              # v0.4.27.0: la noticia de un jugador abre su ficha
                        continue
                    accion = elegida.get('accion') if elegida else None
                    if accion and accion.get('pantalla'):
                        estado['noticias_sel'] = max(0, min(sel, total - 1))
                        if accion.get('solo_ofertas') and accion['pantalla'] == 'buscador_screen':
                            from alpha_football.ui import buscador_screen as _BS
                            b = _BS._estado_busq(estado)
                            b['filtros'] = dict(_BS.FILTROS_BASE, solo_ofertas=True)
                            b['orden'], b['desc'], b['buscado'], b['sel'], b['scroll'] = 'ovr', True, True, 0, 0
                            estado.pop('busq_resultados', None)
                        return accion['pantalla']
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
            elif ev.type == pygame.MOUSEWHEEL:
                rueda -= ev.y
        sel = max(0, min(sel, max(0, total - 1)))
        if objetivo is not None or sel != int(estado.get('noticias_sel', 0) or 0):
            _a_la_vista(estado, sel, total)
        if rueda:
            estado['noticias_scroll'] = max(0, min(int(estado.get('noticias_scroll', 0) or 0) + rueda,
                                                   max(0, total - FILAS_VISIBLES)))
        if click:
            if _volver().collidepoint(click):
                return 'league_screen'
            seccion = M.seccion_en(click)
            if seccion:
                return M.ir_a_seccion(estado, seccion, 'noticias_screen')
            if not total and R_ACCION.collidepoint(click):
                return 'calendario_screen'
            desde = int(estado.get('noticias_scroll', 0) or 0)
            for fila in range(min(FILAS_VISIBLES, max(0, total - desde))):
                if rect_fila(fila).collidepoint(click):
                    sel = desde + fila
                    break
            else:
                elegida = lista[sel] if total else None
                if tiene_jugadores(elegida) and (rect_ver_ficha(elegida).collidepoint(click) or rect_foto(elegida).collidepoint(click)):
                    abrir_ficha(estado, elegida)                  # v0.4.27.0: botón VER FICHA
                else:
                    accion = elegida.get('accion') if elegida else None
                    if accion and accion.get('pantalla') and R_ACCION.collidepoint(click):
                        estado['noticias_sel'] = sel
                        if accion.get('solo_ofertas') and accion['pantalla'] == 'buscador_screen':
                            from alpha_football.ui import buscador_screen as _BS
                            b = _BS._estado_busq(estado)
                            b['filtros'] = dict(_BS.FILTROS_BASE, solo_ofertas=True)
                            b['orden'], b['desc'], b['buscado'], b['sel'], b['scroll'] = 'ovr', True, True, 0, 0
                            estado.pop('busq_resultados', None)
                        return accion['pantalla']
        estado['noticias_sel'] = sel
        if click:
            _a_la_vista(estado, sel, total)
        actual = lista[sel] if total else None
        if actual:
            N.marcar_leida(estado, actual['id'])

        mundo.fondo(screen, O.SECCION)
        from alpha_football import correo
        M.barra_nav(screen, 'oficina', mouse_pos, correo.no_leidos(estado))
        _dibujar_lista(screen, estado, lista, sel, mouse_pos)
        _dibujar_detalle(screen, estado, actual, mouse_pos)
        aviso = estado.get('noticias_aviso')
        if aviso and pygame.time.get_ticks() < aviso[1]:
            M.aviso(screen, aviso[0], (R_DETALLE.centerx, 660), malo=True)
        if estado.get('_noticias_ficha'):
            _dibujar_overlay_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en noticias_screen: {e}", exc_info=True)
        return 'league_screen'
