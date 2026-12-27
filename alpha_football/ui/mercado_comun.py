# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO COMÚN DE NEGOCIACIONES
Las cinco pantallas (Negociar, Favoritos, Ofertas, Historial y Ojeador) comparten las pestañas de arriba y la
franja de presupuesto, plantilla y mercado. Aquí viven también la figura del jugador y la comparación con tu
titular, para que todas las digan igual.
"""
from __future__ import annotations

import logging
import math
from typing import Optional

import pygame

from alpha_football.ui import manga as M, mundo, navegacion, personajes, vinetas

logger = logging.getLogger(__name__)

SECCION = 'negociaciones'
PESTANAS = [('buscador_screen', "Negociar"), ('mira_screen', "En la mira"), ('ofertas_screen', "Ofertas"),
            ('historial_pases_screen', "Historial"), ('ojeador_screen', "Ojeador")]
AZUL, AZUL_CLARO, CELESTE = (62, 100, 156), (190, 208, 236), (128, 178, 240)
LENGUA = {'buscador_screen': M.TINTA, 'mira_screen': mundo.MANILA, 'ofertas_screen': M.PAPEL,
          'historial_pases_screen': AZUL, 'ojeador_screen': mundo.MANILA}       # las mismas carpetas de la portada
DENTRO_DE = {'favoritos_screen': 'mira_screen'}      # el tablero de favoritos es una sección de En la mira
R_ESTADO = pygame.Rect(24, 8, 1070, 48)
Y_LENGUAS = 62
R_FILO = pygame.Rect(0, 98, 1280, 6)          # el borde de la carpeta abierta, del color de su lengüeta
Y_CONTENIDO = 116
VIGENCIA_MS = 500


def rects_pestanas() -> dict:
    return {c: pygame.Rect(24 + i * 247, Y_LENGUAS, 243, 36) for i, (c, _t) in enumerate(PESTANAS)}


# ════════════════════════════════════════════════════════════ cambiar de pantalla
def _limpiar(estado: dict) -> None:
    """Lo que no debe quedar abierto al pasar a otra pestaña."""
    for clave in ('ficha_mercado', 'filtros_abierto', 'texto_activo', 'contra_abierta', 'contra_monto',
                  '_ojeador_recs'):
        estado.pop(clave, None)
    for clave in ('busq', 'fav', 'hist'):
        if isinstance(estado.get(clave), dict):
            estado[clave]['texto_activo'] = False
    if isinstance(estado.get('busq'), dict):
        estado['busq'].pop('borrador', None)
        estado['busq'].pop('puestos_abierto', None)


def atender(estado: dict, actual: str, eventos: list) -> tuple:
    """Tab / Mayús+Tab y el clic en una pestaña (LB / RB llegan como ese clic). Devuelve (destino, lo demás)."""
    claves, actual = [c for c, _t in PESTANAS], DENTRO_DE.get(actual, actual)
    destino, resto = None, []
    for ev in eventos:
        nuevo = None
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_TAB:
            paso = -1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1
            nuevo = claves[(claves.index(actual) + paso) % len(claves)]
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            nuevo = next((c for c, r in rects_pestanas().items() if r.collidepoint(ev.pos)), None)
        if nuevo is None:
            resto.append(ev)
        elif nuevo != actual:
            destino = nuevo
    if destino:
        _limpiar(estado)
    return destino, resto


# ════════════════════════════════════════════════════════════ cabecera
def _mercado(estado: dict) -> tuple:
    """(abierto, texto, días que faltan para el cierre o la apertura); se recalcula como mucho dos veces por segundo."""
    ahora, liga = pygame.time.get_ticks(), estado.get('liga')
    clave = (id(liga), getattr(liga, 'jornada_actual', 0), estado.get('temporada'))
    cache = estado.get('_merc_estado')
    if cache and cache[0] == clave and ahora - cache[1] < VIGENCIA_MS:
        return cache[2]
    try:
        from alpha_football import temporada as T
        dias = T.dias_para_cierre(estado)
        if dias is None:
            falta = (T.proxima_apertura(estado) - T.fecha(estado)).days
            r = (False, (f"Cerrado, abre en {falta} día{'s' if falta != 1 else ''}" if falta > 0 else "Cerrado")
                 + " (negociar sí puedes)", max(0, falta))
        elif dias <= 0:
            r = (True, "Abierto, ¡cierra hoy!", 0)
        else:
            r = (True, f"Abierto, queda{'n' if dias != 1 else ''} {dias} día{'s' if dias != 1 else ''}", dias)
    except Exception as e:
        logger.error(f"No se pudo leer el estado del mercado: {e}")
        r = (False, "Sin datos", None)
    estado['_merc_estado'] = (clave, ahora, r)
    return r


def mercado(estado: dict) -> tuple:
    """(abierto, texto) del mercado."""
    return _mercado(estado)[:2]


def _reloj(screen, centro: tuple, radio: int, abierto: bool, dias: Optional[int]) -> None:
    """El reloj del cierre, como el de la portada: la porción que queda; roja los últimos tres días."""
    pygame.draw.circle(screen, M.PAPEL, centro, radio + 3)
    pygame.draw.circle(screen, M.TINTA, centro, radio)
    x, y = centro
    if abierto and dias is not None:
        k = max(.03, min(1.0, dias / 62))
        n = max(2, round(k * 40))
        M.poligono(screen, [centro] + [(x + math.sin(2 * math.pi * k * i / n) * (radio - 3), y - math.cos(2 * math.pi * k * i / n) * (radio - 3))
                                       for i in range(n + 1)], M.ROJO if dias <= 3 else CELESTE)
        a = 2 * math.pi * k
        pygame.draw.line(screen, M.PAPEL, centro, (x + math.sin(a) * (radio - 4), y - math.cos(a) * (radio - 4)), 3)
    else:
        pygame.draw.line(screen, M.PAPEL, centro, (x, y - radio + 6), 3)
        pygame.draw.line(screen, M.PAPEL, centro, (x + radio // 2, y), 3)
    pygame.draw.circle(screen, M.PAPEL, centro, 3)


def franja_estado(screen, estado: dict) -> None:
    """Lo que hay para gastar, las plazas de la plantilla (un cupo por raya) y el reloj del mercado: siempre en el mismo sitio."""
    from alpha_football.market import PLANTILLA_MAXIMA
    mi, r = estado.get('mi_equipo'), R_ESTADO
    M.insignia(screen, mi, (r.x + 22, r.centery), 46)
    saldo = int(getattr(mi, 'balance', 0) or 0)
    from alpha_football import rescate
    if rescate.tiene_deuda(estado):          # debiéndole al presidente solo se ficha con lo que entró por ventas
        saldo = min(saldo, rescate.bolsa_ventas(estado))
    d = M.texto(screen, M_dinero(contar(estado, 'caja', saldo)), (r.x + 54, r.centery + 2), 52, 'titulo',
                M.ROJO_CLARO if saldo < 0 else M.PAPEL, 'midleft', 230)
    M.texto(screen, "para", (d.right + 12, r.centery - 9), 17, 'negrita', AZUL_CLARO, 'midleft')
    M.texto(screen, "gastar", (d.right + 12, r.centery + 10), 17, 'negrita', AZUL_CLARO, 'midleft')

    n, x = len(getattr(mi, 'jugadores', []) or []), r.x + 400
    for i in range(PLANTILLA_MAXIMA):
        raya = pygame.Rect(x + i * 8, r.y + 5, 5, 17)
        pygame.draw.rect(screen, (M.ROJO_CLARO if n >= PLANTILLA_MAXIMA else M.PAPEL) if i < n else AZUL, raya)
    libres = PLANTILLA_MAXIMA - n
    M.texto(screen, f"{n} en plantilla, " + (f"{libres} plaza{'s' if libres != 1 else ''} libre{'s' if libres != 1 else ''}" if libres > 0
                                             else "no cabe nadie"), (x, r.y + 36), 17, 'negrita', AZUL_CLARO, 'midleft', 330)

    abierto, _t, dias = _mercado(estado)
    cx = r.x + 782
    _reloj(screen, (cx, r.centery), 20, abierto, dias)
    if dias is None:
        grande, chico = "Sin datos", "del mercado"
    elif abierto:
        grande, chico = ("¡Último día!", "el mercado cierra hoy") if dias <= 0 else (f"{dias} día{'s' if dias != 1 else ''}", "para el cierre del mercado")
    else:
        grande = "Mercado cerrado"
        chico = f"abre en {dias} día{'s' if dias != 1 else ''}, negociar sí puedes" if dias else "negociar sí puedes"
    M.texto(screen, grande, (cx + 34, r.y + 16), 28, 'titulo', M.ROJO_CLARO if abierto and dias is not None and dias <= 3 else M.PAPEL,
            'midleft', r.right - cx - 40)
    M.texto(screen, chico, (cx + 34, r.y + 38), 16, 'negrita', AZUL_CLARO, 'midleft', r.right - cx - 40, 14)


def _lengua(screen, r: pygame.Rect, color: tuple) -> None:
    M.poligono(screen, [(r.x, r.bottom), (r.x + 12, r.y), (r.right - 13, r.y), (r.right - 1, r.bottom)], color)


def cabecera(screen, estado: dict, actual: str, mouse_pos, r_volver=M.R_VOLVER, titulo: str = '', t_volver: str = "VOLVER") -> None:
    """El escritorio con sus cinco lengüetas de carpeta (la abierta sigue en el filo), VOLVER y la franja de estado. Con `titulo`, una sola
    lengüeta con ese nombre (la mesa de negociación)."""
    mundo.fondo(screen, SECCION)
    franja_estado(screen, estado)
    M.boton(screen, r_volver, t_volver, pygame.Rect(r_volver).collidepoint(mouse_pos))
    if titulo:
        r = pygame.Rect(24, Y_LENGUAS, max(243, M.fuente(30, 'titulo').size(titulo)[0] + 60), 36)
        _lengua(screen, r, M.PAPEL)
        pygame.draw.rect(screen, M.PAPEL, R_FILO)
        M.texto(screen, titulo, (r.centerx, r.centery + 2), 30, 'titulo', ancla='center')
        return
    from alpha_football import tratos
    actual = DENTRO_DE.get(actual, actual)
    pendientes = {'ofertas_screen': len(estado.get('ofertas_recibidas') or []), 'mira_screen': tratos.por_ver(estado)}
    for clave, t in PESTANAS:
        r, aqui = rects_pestanas()[clave], clave == actual
        navegacion.registrar(r, t, pestana='mercado', activa=aqui)
        color = LENGUA[clave] if aqui else AZUL if r.collidepoint(mouse_pos) else (40, 72, 118)
        _lengua(screen, r if aqui else r.move(0, 5), color)
        d = M.texto(screen, t, (r.centerx, r.centery + (2 if aqui else 5)), 30 if aqui else 26, 'titulo',
                    M.TINTA if sum(color) > 380 else M.PAPEL, 'center', r.width - 60)
        if pendientes.get(clave):
            M.punto(screen, (d.right + 18, r.centery + 2), pendientes[clave])
    pygame.draw.rect(screen, LENGUA[actual], R_FILO)


def M_dinero(v) -> str:
    """$212.8M / $850K."""
    v = int(v or 0)
    signo, v = "-" if v < 0 else "", abs(v)
    if v >= 1_000_000:
        return f"{signo}${v / 1_000_000:.1f}M"
    return f"{signo}${v / 1000:.0f}K" if v else "$0"


# ════════════════════════════════════════════════════════════ movimiento
def quieto(estado: dict) -> bool:
    return M.LECTURA['quieto'] or not estado.get('animaciones', True)


def entrada(estado: dict, que: str, valor, ms: int = 200) -> float:
    """0 a 1 desde que `que` cambió a `valor` (frena al llegar). Quieto, siempre 1."""
    if quieto(estado):
        return 1.0
    ahora, marcas = pygame.time.get_ticks(), estado.setdefault('_merc_mov', {})
    m = marcas.get(que)
    if m is None or m[0] != valor:
        m = marcas[que] = (valor, ahora)
    k = min(1.0, (ahora - m[1]) / ms)
    return 1 - (1 - k) ** 3


def contar(estado: dict, que: str, valor: int, ms: int = 450) -> int:
    """La cifra que corre hasta su nuevo valor cuando cambia (la primera vez sale puesta)."""
    if quieto(estado):
        return valor
    ahora, marcas = pygame.time.get_ticks(), estado.setdefault('_merc_cifras', {})
    m = marcas.get(que)
    if m is None or m[1] != valor:
        m = marcas[que] = (m[1] if m else valor, valor, ahora)
    k = min(1.0, (ahora - m[2]) / ms)
    return round(m[0] + (valor - m[0]) * (1 - (1 - k) ** 3))


# ════════════════════════════════════════════════════════════ el jugador
def _luz(c: tuple) -> float:
    return c[0] * .3 + c[1] * .59 + c[2] * .11


def color_club(club) -> tuple:
    """El color del club para poner detrás de una cara: el suyo; si es casi blanco, el segundo; si es casi negro, aclarado."""
    if club is None:
        return 104, 122, 150
    from alpha_football import identidad
    ficha = identidad.de(club)
    c = tuple(ficha['principal'])
    if _luz(c) > 215:
        c = tuple(ficha['secundario'])
        if _luz(c) > 215:
            return 150, 162, 182
    if _luz(c) < 40:
        return tuple(round(v * .7 + 60) for v in c)
    return tuple(round(v * .82) for v in c)


def _pintar_cara(j, club, tam: tuple, salto: int, fondo: tuple, zoom: float) -> pygame.Surface:
    w, h = tam
    s = pygame.Surface(tam)
    s.fill(fondo)
    M.trama(s, (0, 0, w, h), [(w, 0), (w, h), (w * .2, h)], 8, 1.5, tuple(round(v * .72) for v in fondo))
    alto = round(h * zoom)
    b = personajes.busto(j, club or '', alto, salto, personajes.tela(club) if club is not None else None)
    y = h - alto if zoom <= 1 else round(h * .5 - alto * 150 / 440)       # de cerca, la cara al centro
    s.blit(b, ((w - b.get_width()) // 2, y))
    return s


def cara(screen, rect, estado: dict, j, club, zoom: float = 1.0, dx: int = 0) -> None:
    """La foto del jugador sobre el color de su club. Se pinta en el hilo de vinetas.py: mientras llega, el color solo.
    `zoom` por encima de 1 acerca la cara (retratos chicos); sin jugador (retirado), una silueta."""
    r, fondo = pygame.Rect(rect), color_club(club)
    if j is None:
        pygame.draw.rect(screen, M.PISTA, r)
        antes = screen.get_clip()
        screen.set_clip(r.clip(antes))
        pygame.draw.ellipse(screen, M.APAGADO, (r.centerx - r.width * .22, r.y + r.height * .18, r.width * .44, r.height * .46))
        pygame.draw.ellipse(screen, M.APAGADO, (r.centerx - r.width * .42, r.y + r.height * .68, r.width * .84, r.height * .7))
        screen.set_clip(antes)
        return
    salto = personajes.salto_guardado(estado, j)
    clave = ('cara_mercado', r.size, tuple(personajes.rasgos(j, salto).values()), getattr(club, 'nombre', club), fondo, zoom)
    if clave not in M._CAPAS:
        vinetas.encargar(clave, lambda: M.capa(clave, lambda: _pintar_cara(j, club, r.size, salto, fondo, zoom)), 0)
        pygame.draw.rect(screen, fondo, r)
        return
    s = M.capa(clave, lambda: _pintar_cara(j, club, r.size, salto, fondo, zoom))
    if dx:
        pygame.draw.rect(screen, fondo, r)
        antes = screen.get_clip()
        screen.set_clip(r.clip(antes))
        screen.blit(s, r.move(dx, 0))
        screen.set_clip(antes)
    else:
        screen.blit(s, r)


def escena_ojeador(screen, estado: dict, hoja: pygame.Rect, y: int, alto: int) -> None:
    """La lupa del ojeador a lo ancho de una hoja de manila, `y` píxeles por debajo de su borde."""
    from alpha_football.ui import hub_secciones as H
    r = pygame.Rect(0, hoja.y + y, min(hoja.width, alto * 5 // 3), alto)       # más ancha, la lupa se corta
    r.centerx = hoja.centerx
    H._escena(screen, r, estado, 'ojeador_screen', mundo.MANILA)
    tono = screen.get_at((r.x + 2, r.y + 2))                       # el papel de la escena, para que no se note el corte
    pygame.draw.rect(screen, tono, (hoja.x, hoja.y, hoja.width, y))
    pygame.draw.rect(screen, tono, (hoja.x, r.y, r.x - hoja.x, alto))
    pygame.draw.rect(screen, tono, (r.right, r.y, hoja.right - r.right, alto))
    pygame.draw.rect(screen, tono, (hoja.x, r.bottom, hoja.width, hoja.bottom - r.bottom))


def minimo(px: int = 14) -> int:
    """La letra más chica: con el texto grande, un número menor mide lo mismo."""
    return px - 2 if M.LECTURA['texto_grande'] else px


def formas_del_nombre(t: str) -> list:
    """El nombre completo y sus versiones cada vez más cortas: con la inicial, sin el segundo apellido, sin lo que va tras el guion."""
    partes = str(t).split()
    cortes = [k for k in range(len(partes), 0, -1) if k == len(partes) or len(partes[k - 1]) > 3]      # «De» o «El» no cierran un nombre
    r = [' '.join(partes)]
    if len(partes) > 2:
        r += [f"{partes[0][0]}. {' '.join(partes[1:k])}" for k in cortes if k > 1]
    r += [' '.join(partes[:k]) for k in cortes[1:]]
    return r + [r[-1].split('-')[0]]


def nombre(screen, t: str, pos, px: int, estilo: str = 'titulo', color=M.TINTA, ancla: str = 'topleft', ancho: int = 999, minimo: int = 14) -> pygame.Rect:
    """Un nombre de persona que nunca sale cortado: si no cabe ni con la letra mínima, va con la inicial («J. Fernández-Villaseñor») y, si
    aun así sobra, sin el segundo apellido."""
    f, opciones = M.fuente(minimo, estilo), formas_del_nombre(t)
    return M.texto(screen, next((o for o in opciones if f.size(o)[0] <= ancho), opciones[-1]), pos, px, estilo, color, ancla, ancho, minimo)


def fila_de_lista(screen, rect, elegida: bool, encima: bool, k: float = 1.0) -> None:
    """Una tira de papel sobre el escritorio; la elegida, celeste y con una punta hacia lo que abre."""
    r = pygame.Rect(rect)
    if not elegida:
        pygame.draw.rect(screen, M.PAPEL if encima else (238, 241, 247), r)
        return
    M.poligono(screen, [r.topleft, (r.right, r.y), (r.right + round(22 * k), r.centery), (r.right, r.bottom - 1), (r.x, r.bottom - 1)], CELESTE)


def triangulo(screen, x: int, y: int, sube: bool, color: tuple, lado: int = 14) -> None:
    """Sube o baja, con el centro en (x, y)."""
    d = lado // 2 * (-1 if sube else 1)
    pygame.draw.polygon(screen, color, [(x - lado // 2, y - d), (x + lado // 2, y - d), (x, y + d)])


def caja_media(screen, rect, valor, llena: bool = True, px: int = 28) -> None:
    """Media (en tinta) o techo (en papel) dentro de una lista."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, M.TINTA if llena else M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 2)
    M.texto(screen, valor, (r.centerx, r.centery + 1), px, 'titulo', M.PAPEL if llena else M.TINTA, 'center', r.width - 4, 15)


# ════════════════════════════════════════════════════════════ la ficha completa, encima de cualquiera de estas pantallas
def abrir_ficha(estado: dict, j, club, detalle: str = '') -> bool:
    """La abre para `j`. Si ya no existe (se retiró), no hace nada y devuelve False."""
    if j is None:
        return False
    estado['ficha_mercado'] = (j, club, detalle)
    return True


def _acciones(estado: dict, j) -> list:
    from alpha_football import negociacion as N
    from alpha_football.ui import ficha_jugador as FJ
    r = []
    if FJ.puede_ser_favorito(estado, j):
        r.append(('favorito', "QUITAR DE FAVORITOS (F)" if N.es_favorito(estado, j) else "A FAVORITOS (F)", pygame.K_f))
    return r + [('cerrar', "CERRAR (Esc)", None)]


def atender_ficha(estado: dict, eventos: list) -> bool:
    """Con la ficha abierta se queda con todos los eventos. True si pidieron cerrar el juego."""
    from alpha_football.ui import ficha_jugador as FJ
    for ev in eventos:
        abierta = estado.get('ficha_mercado')
        if ev.type == pygame.QUIT:
            return True
        if not isinstance(abierta, tuple):
            estado.pop('ficha_mercado', None)
            break
        teclas = [ev.key] if ev.type == pygame.KEYDOWN else []
        click = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
        clave = FJ.accion_ventana(_acciones(estado, abierta[0]), teclas, click)
        if clave == 'favorito':
            FJ.alternar_favorito(estado, abierta[0])
        elif clave == 'cerrar':
            estado.pop('ficha_mercado', None)
    return False


def dibujar_ficha(screen, estado: dict, mouse_pos) -> None:
    from alpha_football.ui import ficha_jugador as FJ
    abierta = estado.get('ficha_mercado')
    if isinstance(abierta, tuple):
        j, club, detalle = abierta
        FJ.dibujar_ventana(screen, j, _acciones(estado, j), mouse_pos, detalle, None, club or "Agente libre")


def once(estado: dict) -> list:
    """Tu once titular (el que tienes puesto; si no hay, el mejor 4-3-3)."""
    mi = estado.get('mi_equipo')
    if mi is None:
        return []
    jugadores = list(getattr(mi, 'jugadores', []) or [])
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    idx = [i for i in (getattr(alin, 'titulares', None) or []) if 0 <= i < len(jugadores)]
    if not idx:
        try:
            from alpha_football.formaciones import mejor_once
            idx = mejor_once(jugadores, "4-3-3")
        except Exception as e:
            logger.error(f"No se pudo armar el once para comparar: {e}")
    return [jugadores[i] for i in idx]


def _puesto(j) -> str:
    try:
        from alpha_football.posiciones import puesto_de
        return puesto_de(j)
    except Exception:
        return j.posicion


def titular_de(estado: dict, j, titulares: Optional[list] = None):
    """El titular contra el que se mide a `j`: el más flojo de su puesto exacto y, si no hay, de su línea."""
    titulares = once(estado) if titulares is None else titulares
    linea = [t for t in titulares if t.posicion == j.posicion and t is not j]
    exactos = [t for t in linea if _puesto(t) == _puesto(j)]
    return min(exactos or linea, key=lambda t: t.overall, default=None)


def comparacion(estado: dict, j) -> tuple:
    """('+4 sobre Peluca (82)', 4). Se calcula una vez por jugador y once."""
    mi = estado.get('mi_equipo')
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    firma = (id(mi), len(getattr(mi, 'jugadores', []) or []), tuple(getattr(alin, 'titulares', None) or ()))
    cache = estado.get('_merc_comp')
    if not cache or cache[0] != firma:
        cache = estado['_merc_comp'] = (firma, once(estado), {})
    r = cache[2].get((id(j), j.overall))
    if r is None:
        t = titular_de(estado, j, cache[1])
        if t is None:
            r = ("Nadie ocupa su puesto", 0)
        else:
            d = j.overall - t.overall
            nombre = t.apellido or t.nombre
            r = (f"{d:+d} sobre {nombre} ({t.overall})" if d else f"Igual que {nombre} ({t.overall})", d)
        cache[2][(id(j), j.overall)] = r
    return r
