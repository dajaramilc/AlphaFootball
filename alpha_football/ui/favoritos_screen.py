# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — NEGOCIACIONES > FAVORITOS (Pygame)
El tablero de seguimiento: una tarjeta con foto por cada jugador que marcaste, y en ella qué cambió desde que lo sigues (media,
precio, club). Abajo, lo que puedes hacer con el elegido. Con pocos seguidos, el ojeador rellena los huecos con propuestas.
Teclado: flechas elegir · Enter negociar · V ficha · Supr quitar · clic en la caja para escribir · Esc volver.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import negociacion as N
from alpha_football.posiciones import puesto_de
from alpha_football.ui import buscador_screen as B, ficha_jugador as FJ, manga as M, mercado_comun as MC, mundo, navegacion

logger = logging.getLogger(__name__)

R_VOLVER = pygame.Rect(M.R_VOLVER)
R_NOMBRE = pygame.Rect(24, 116, 360, 36)
N_PROPUESTAS = COLUMNAS = 3
FILAS_VISIBLES = 2                                 # filas de tarjetas a la vista
R_LISTA = pygame.Rect(24, 164, 1232, 460)
ALTO = 224
R_PIE = pygame.Rect(24, 636, 1232, 58)             # el elegido y lo que puedes hacer con él
R_IR = pygame.Rect(956, 124, 300, 48)


def rect_tarjeta(i: int) -> pygame.Rect:
    """El sitio `i` del tablero (0 arriba a la izquierda)."""
    return pygame.Rect(24 + i % COLUMNAS * 414, R_LISTA.y + i // COLUMNAS * (ALTO + 12), 404, ALTO)


def rects_propuestas(vacia: bool = True) -> list:
    """Las propuestas: grandes si aún no sigues a nadie; si no, en la segunda fila del tablero."""
    if not vacia:
        return [rect_tarjeta(COLUMNAS + i) for i in range(N_PROPUESTAS)]
    return [pygame.Rect(24 + i * 414, 192, 404, 500) for i in range(N_PROPUESTAS)]


def rects_seguir(vacia: bool = True) -> list:
    if vacia:
        return [pygame.Rect(r.x + 16, r.bottom - 56, r.width - 32, 44) for r in rects_propuestas()]
    return [pygame.Rect(r.x + 162, r.bottom - 54, r.width - 174, 42) for r in rects_propuestas(False)]


def _rects() -> dict:
    y = R_PIE.y + 7
    return {'fichar': pygame.Rect(720, y, 178, 44), 'prestamo': pygame.Rect(908, y, 122, 44), 'ficha': pygame.Rect(1040, y, 104, 44),
            'favorito': pygame.Rect(1154, y, 94, 44)}


def cambios(estado: dict, items: list) -> dict:
    """{id(jugador): [frases]} con lo que cambió desde que lo sigues. Al que no tiene foto (partida vieja) se la
    toma hoy y se compara desde ahora."""
    fotos, r = N.fotos_favoritos(estado), {}
    for j, club, _et in items:
        antes = fotos.get(j.nombre_completo)
        if antes is None:
            antes = fotos[j.nombre_completo] = N.foto_favorito(j, club)
        frases = []
        dif = N.precio_fichaje(j) - int(antes.get('precio', 0) or 0)
        if abs(dif) >= 100_000:
            frases.append(f"{'+' if dif > 0 else '-'}{B._dinero(abs(dif))}")
        media = j.overall - int(antes.get('media', j.overall) or j.overall)
        if media:
            frases.append(f"{media:+d} media")
        ahora = getattr(club, 'nombre', '') or ''
        if antes.get('club') and ahora != antes['club']:
            frases.append("otro club" if ahora else "quedó libre")
        if club is not None and 0 < int(getattr(j, 'contrato_anios', 0) or 0) <= 1:
            frases.append("acaba contrato")
        r[id(j)] = frases
    return r


def propuestas(estado: dict) -> list:
    """Sin favoritos: los del ojeador para esta ventana y, si no alcanzan, los mejores que puedes pagar; nunca uno que ya sigues."""
    mi = estado.get('mi_equipo')
    clave = (tuple(N._clave_ventana(estado)), int(mi.balance), len(mi.jugadores))
    cache = estado.get('_fav_prop')
    if not cache or cache[0] != clave:
        try:
            lista_ = [(j, c, e) for j, c, e, _p, _m in N.recomendaciones_ojeador(estado)]
            if len(lista_) < N_PROPUESTAS * 2:
                ya = {id(x[0]) for x in lista_}
                pool = [x for x in N.pool_buscador(estado) if N.precio_fichaje(x[0]) <= mi.balance and id(x[0]) not in ya]
                lista_ += N.mejores(pool, N_PROPUESTAS * 2)
        except Exception as e:
            logger.error(f"No se pudieron armar las propuestas de favoritos: {e}")
            lista_ = []
        cache = estado['_fav_prop'] = (clave, lista_)
    return [x for x in cache[1] if not N.es_favorito(estado, x[0])][:N_PROPUESTAS]


def _estado(estado: dict) -> dict:
    return estado.setdefault('fav', {'nombre': '', 'texto_activo': False, 'sel': 0, 'scroll': 0})


def lista(estado: dict) -> list:
    """Favoritos vigentes filtrados por el texto de búsqueda (sin tildes ni mayúsculas)."""
    f, ahora = _estado(estado), pygame.time.get_ticks()        # buscarlos recorre todas las ligas: una vez por segundo basta
    mi = estado.get('mi_equipo')
    clave = (tuple(N._favs(estado)), id(mi), len(getattr(mi, 'jugadores', []) or []), str(estado.get('fecha')), getattr(estado.get('liga'), 'jornada_actual', 0))
    cache = estado.get('_fav_lista')
    if not cache or cache[0] != clave or not 0 <= ahora - cache[1] < 1000:
        cache = estado['_fav_lista'] = (clave, ahora, N.favoritos(estado))
    favs = cache[2]
    if not f['nombre'].strip():
        return favs
    return N.filtrar(favs, {'nombre': f['nombre']})


PASOS = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -COLUMNAS, pygame.K_DOWN: COLUMNAS}


def _filas(n: int) -> int:
    return -(-n // COLUMNAS)


def _rodar(f: dict, fila: int, n: int) -> None:
    """Mueve el tablero y se lleva la selección para que siga a la vista."""
    f['scroll'] = max(0, min(fila, _filas(n) - FILAS_VISIBLES))
    f['sel'] = max(f['scroll'] * COLUMNAS, min(f['sel'], (f['scroll'] + FILAS_VISIBLES) * COLUMNAS - 1, n - 1))


def hay_huecos(estado: dict) -> bool:
    """¿Sobra la segunda fila del tablero? Ahí van las propuestas."""
    return len(N._favs(estado)) <= COLUMNAS and not _estado(estado)['nombre'].strip()


def _resumen(estado: dict, res: list) -> str:
    movidos = sum(1 for frases in cambios(estado, res).values() if frases)
    if not res:
        return ""
    return f"{movidos} con novedades desde que los sigues" if movidos > 1 else "Uno trae novedades" if movidos else "Sin novedades: siguen igual que cuando los marcaste"


def _mensaje(estado, texto, color='verde') -> None:
    estado['fav_msg'] = (texto, pygame.time.get_ticks() + 3000, color)


def _negociar(estado: dict, item) -> Optional[str]:
    j, club, _et = item
    try:
        from alpha_football.market import puede_fichar
        ok, motivo = puede_fichar(estado['mi_equipo'], j, 0)
    except Exception as e:
        logger.error(f"puede_fichar falló en favoritos: {e}")
        ok, motivo = True, ""
    if ok:
        return N.iniciar_negociacion(estado, j, club, 'fichaje', 'favoritos_screen')
    _mensaje(estado, motivo, 'rojo')
    return None


def _quitar(estado: dict, item) -> None:
    N.quitar_favorito(estado, item[0])
    _mensaje(estado, f"{item[0].nombre_completo} quitado de favoritos")


# ════════════════════════════════════════════════════════════ dibujo
def _quien(screen, x: int, y: int, w: int, j, club, color=M.TINTA, chico=M.GRIS, escudo: bool = True) -> None:
    """Nombre, apellido y su club con escudo, en 74 px de alto."""
    M.texto(screen, j.nombre, (x, y + 8), 17, 'negrita', chico, 'midleft', w, 14)
    MC.nombre(screen, j.apellido or j.nombre, (x, y + 33), 34, 'titulo', color, 'midleft', w, 20)
    corre = 32 if club is not None and escudo else 0
    if corre:
        M.insignia(screen, club, (x + 13, y + 64), 28)
    M.texto(screen, getattr(club, 'nombre', 'Agente libre'), (x + corre, y + 64), 17, 'negrita', color, 'midleft', w - corre, MC.minimo())


def _foto(screen, r: pygame.Rect, estado: dict, j, club) -> None:
    MC.cara(screen, r, estado, j, club, 1.02)
    chip = pygame.Rect(r.x, r.bottom - 28, r.width, 28)
    pygame.draw.rect(screen, M.TINTA, chip)
    M.texto(screen, f"{puesto_de(j)}, {j.edad} años", (chip.x + 10, chip.centery), 17, 'negrita', M.PAPEL, 'midleft', chip.width - 16)


def _sello(screen, t: str, centro: tuple) -> None:
    """El sello rojo de lo que no puede pasar de largo."""
    def crear():
        w = M.fuente(22, 'titulo').size(t)[0] + 20
        s = pygame.Surface((w, 34), pygame.SRCALPHA)
        s.fill(M.PAPEL)
        pygame.draw.rect(s, M.ROJO, s.get_rect(), 3)
        M.texto(s, t, (w // 2, 18), 22, 'titulo', M.ROJO, 'center')
        return pygame.transform.rotozoom(s, 7, 1)
    s = M.capa(('sello_fav', t), crear)
    screen.blit(s, s.get_rect(center=centro))


def _novedad(j, club, antes: dict) -> str:
    ahora = getattr(club, 'nombre', '') or ''
    if antes.get('club') and ahora != antes['club']:
        return "¡SE MUDÓ!" if ahora else "QUEDÓ LIBRE"
    if club is not None and 0 < int(getattr(j, 'contrato_anios', 0) or 0) <= 1:
        return "ÚLTIMO AÑO"
    return ''


def _dibujar_tarjeta(screen, r: pygame.Rect, estado: dict, item, elegida: bool, encima: bool) -> None:
    """Un seguido: la foto y, al lado, cómo estaba cuando empezaste a mirarlo y cómo está hoy."""
    j, club, _et = item
    antes = N.fotos_favoritos(estado).get(j.nombre_completo) or N.foto_favorito(j, club)
    mundo.hoja(screen, MC.SECCION, r, M.PAPEL if elegida or encima else mundo.MANILA)
    foto = pygame.Rect(r.x, r.y, 150, r.height)
    _foto(screen, foto, estado, j, club)
    sello = _novedad(j, club, antes)
    if sello:
        _sello(screen, sello, (foto.centerx, foto.bottom - 52))
    x, w = foto.right + 14, r.right - foto.right - 26
    _quien(screen, x, r.y + 10, w, j, club, chico=(92, 70, 30) if not (elegida or encima) else M.GRIS)

    era = int(antes.get('media', j.overall) or j.overall)
    d = M.texto(screen, j.overall, (x, r.y + 122), 62, 'titulo', ancla='midleft')
    dif = j.overall - era
    tinta = M.ROJO if dif < 0 else M.TINTA
    if dif:
        MC.triangulo(screen, d.right + 19, r.y + 110, dif > 0, tinta)
    M.texto(screen, f"{abs(dif)} de media" if dif else "la misma media", (d.right + (32 if dif else 12), r.y + 111), 18, 'negrita', tinta, 'midleft',
            r.right - d.right - 40, 14)
    M.texto(screen, f"era {era} al seguirlo" if dif else "desde que lo sigues", (d.right + 12, r.y + 132), 16, 'texto', ancla='midleft',
            ancho=r.right - d.right - 22, minimo=14)

    precio, costaba = N.precio_fichaje(j), int(antes.get('precio', 0) or 0)      # la línea sube o baja con su precio
    cambio = (precio - costaba) / max(1, costaba) if abs(precio - costaba) >= 100_000 else 0
    y0 = r.y + 184
    y1 = y0 - round(max(-1.0, min(1.0, cambio * 2)) * 16)
    if cambio:
        x0, x1 = x + 8, x + 78
        pygame.draw.line(screen, M.TINTA, (x0, y0), (x1, y1), 4)
        pygame.draw.circle(screen, M.TINTA, (x0, y0), 5)
        pygame.draw.circle(screen, M.PAPEL, (x0, y0), 2)
        pygame.draw.circle(screen, M.ROJO if cambio > 0 else MC.AZUL, (x1, y1), 8)
        M.texto(screen, B._dinero(precio), (x1 + 18, r.y + 175), 30, 'titulo', ancla='midleft', ancho=r.right - x1 - 26)
        M.texto(screen, f"antes {B._dinero(costaba)}", (x1 + 18, r.y + 200), 16, 'texto', ancla='midleft', ancho=r.right - x1 - 26)
    else:
        M.texto(screen, B._dinero(precio), (x, r.y + 175), 34, 'titulo', ancla='midleft', ancho=w)
        M.texto(screen, "cuesta lo mismo", (x, r.y + 201), 16, 'texto', ancla='midleft', ancho=w)
    if elegida:
        g = 2 + round(3 * MC.entrada(estado, 'fav_sel', id(j), 140))
        pygame.draw.rect(screen, MC.CELESTE, r.inflate(g * 2, g * 2), g)


def _dibujar_propuestas(screen, estado: dict, mouse_pos, vacia: bool = True) -> None:
    """Los que te convienen y aún no sigues: tres afiches si la lista está vacía; si no, tarjetas azules en los huecos del tablero."""
    if vacia:
        M.texto(screen, "Todavía no le echas el ojo a nadie", (24, 138), 46, 'titulo', M.PAPEL, 'midleft', 900)
        M.texto(screen, "Estos te convienen. Síguelos y aquí verás si suben, si bajan o si se mudan sin avisar.", (24, 172), 19, 'negrita', MC.AZUL_CLARO,
                'midleft', 900)
        M.boton(screen, R_IR, "BUSCAR EN NEGOCIAR", R_IR.collidepoint(mouse_pos), principal=True)
    for i, ((j, club, _et), r, bs) in enumerate(zip(propuestas(estado), rects_propuestas(vacia), rects_seguir(vacia))):
        navegacion.registrar(rect_mirar(r, vacia), "VER FICHA")
        if vacia:
            k = MC.entrada(estado, f'afiche{i}', id(j), 220 + i * 90)
            mundo.hoja(screen, MC.SECCION, r, mundo.MANILA)
            foto = pygame.Rect(r.x, r.y, r.width, 300)
            MC.cara(screen, foto, estado, j, club, 1.06, round((1 - k) * 60))
            M.insignia(screen, club, (r.right - 44, r.y + 46), 64)
            chip = pygame.Rect(r.x, foto.bottom - 30, 130, 30)
            pygame.draw.rect(screen, M.TINTA, chip)
            M.texto(screen, f"{puesto_de(j)}, {j.edad} años", (chip.x + 12, chip.centery), 18, 'negrita', M.PAPEL, 'midleft', 112)
            _quien(screen, r.x + 16, foto.bottom + 8, 250, j, club, chico=(92, 70, 30), escudo=False)
            M.texto(screen, j.overall, (r.right - 16, foto.bottom + 46), 84, 'titulo', ancla='midright')
            M.texto(screen, B._dinero(N.precio_fichaje(j)), (r.x + 16, foto.bottom + 110), 36, 'titulo', ancla='midleft', ancho=150)
            M.texto(screen, MC.comparacion(estado, j)[0], (r.right - 16, foto.bottom + 110), 19, 'negrita', ancla='midright', ancho=214, minimo=14)
        else:
            pygame.draw.rect(screen, (40, 72, 118), r)
            pygame.draw.rect(screen, MC.AZUL, r, 3)
            _foto(screen, pygame.Rect(r.x, r.y, 150, r.height), estado, j, club)
            x, w = r.x + 164, r.width - 176
            _quien(screen, x, r.y + 10, w, j, club, M.PAPEL, MC.AZUL_CLARO)
            d = M.texto(screen, j.overall, (x, r.y + 122), 56, 'titulo', M.PAPEL, 'midleft')
            M.texto(screen, B._dinero(N.precio_fichaje(j)), (d.right + 14, r.y + 112), 22, 'negrita', M.PAPEL, 'midleft', r.right - d.right - 22)
            M.texto(screen, "te convendría", (d.right + 14, r.y + 134), 16, 'negrita', MC.CELESTE, 'midleft', r.right - d.right - 22)
        M.boton(screen, bs, "☆ SEGUIR", bs.collidepoint(mouse_pos))


def rect_mirar(r: pygame.Rect, vacia: bool) -> pygame.Rect:
    """La foto de una propuesta: un clic abre su ficha."""
    return pygame.Rect(r.x, r.y, r.width, 300) if vacia else pygame.Rect(r.x, r.y, 150, r.height)


def _dibujar_pie(screen, estado: dict, item, mouse_pos) -> None:
    """El elegido frente a tu titular, si te alcanza y si vendría; a la derecha, los botones."""
    j, club, _et = item
    pygame.draw.rect(screen, M.TINTA, R_PIE)
    pygame.draw.rect(screen, MC.CELESTE, (R_PIE.x, R_PIE.y, 8, R_PIE.height))
    trato = B._trato(estado, j, club)
    falta = N.precio_fichaje(j) - int(getattr(estado['mi_equipo'], 'balance', 0) or 0)
    comparado, delta = MC.comparacion(estado, j)
    x, w = R_PIE.x + 22, _rects()['fichar'].x - R_PIE.x - 36
    M.texto(screen, f"{j.apellido or j.nombre}: {comparado[0].lower() + comparado[1:]}, " + (f"te faltan {B._dinero(falta)}" if falta > 0 else "te alcanza"),
            (x, R_PIE.y + 19), 22, 'negrita', M.PAPEL, 'midleft', w, 15)
    M.texto(screen, f"Pide {B._dinero(trato['sueldo'])} al año. {trato['texto']}", (x, R_PIE.y + 42), 17, 'texto',
            MC.AZUL_CLARO if trato['quiere'] else M.ROJO_CLARO, 'midleft', w, 14)
    for clave, t in (('fichar', "NEGOCIAR (Enter)"), ('prestamo', "PRÉSTAMO"), ('ficha', "FICHA (V)"), ('favorito', "QUITAR")):
        r = _rects()[clave]
        M.boton(screen, r, t, r.collidepoint(mouse_pos), principal=clave == 'fichar', activo=clave != 'prestamo' or club is not None, px=18)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Pantalla de favoritos. Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        f = _estado(estado)
        estado['texto_activo'] = bool(f['texto_activo'])     # H y los atajos no se comen las letras
        res = lista(estado)
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        ficha = estado.get('ficha_mercado')
        ficha_grande, teclas_ficha = ficha is True, []

        eventos = list(pygame.event.get())
        if isinstance(ficha, tuple):                     # la ficha de una propuesta
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        elif not ficha_grande:
            destino, eventos = MC.atender(estado, 'favoritos_screen', eventos)
            if destino:
                return destino
        vacia = not N._favs(estado)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ficha_grande:                             # la ficha grande lo consume todo
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    click_pos = ev.pos
                elif ev.type == pygame.KEYDOWN:
                    teclas_ficha.append(ev.key)
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    click_pos = ev.pos
                elif ev.button in (4, 5) and R_LISTA.collidepoint(mouse_pos):
                    _rodar(f, f['scroll'] + (-1 if ev.button == 4 else 1), len(res))
            elif ev.type == pygame.KEYDOWN:
                if f['texto_activo']:
                    if ev.key == pygame.K_BACKSPACE:
                        f['nombre'] = f['nombre'][:-1]
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        f['texto_activo'] = False
                    elif ev.unicode and ev.unicode.isprintable() and len(f['nombre']) < 24:
                        f['nombre'] += ev.unicode
                    f['sel'] = 0
                    continue
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    estado['texto_activo'] = False
                    return 'league_screen'
                if vacia and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return 'buscador_screen'
                if ev.key == pygame.K_v and res:
                    estado['ficha_mercado'] = True
                elif ev.key in PASOS and res:
                    f['sel'] = max(0, min(len(res) - 1, f['sel'] + PASOS[ev.key]))
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and res:
                    destino = _negociar(estado, res[min(f['sel'], len(res) - 1)])
                    if destino:
                        return destino
                elif ev.key == pygame.K_DELETE and res:
                    _quitar(estado, res[min(f['sel'], len(res) - 1)])
                    res = lista(estado)

        if ficha_grande:
            click_pos = B.atender_ficha(estado, res[min(f['sel'], len(res) - 1)] if res else None, teclas_ficha,
                                        click_pos, rects)
        if click_pos:
            f['texto_activo'] = R_NOMBRE.collidepoint(click_pos)
            if R_VOLVER.collidepoint(click_pos):
                estado['texto_activo'] = False
                return 'league_screen'
            if vacia and R_IR.collidepoint(click_pos):
                return 'buscador_screen'
            if hay_huecos(estado) and not ficha_grande:
                for (j, club, et), r, bs in zip(propuestas(estado), rects_propuestas(vacia), rects_seguir(vacia)):
                    if bs.collidepoint(click_pos):
                        N.alternar_favorito(estado, j)
                        _mensaje(estado, f"Ahora sigues a {j.nombre_completo}")
                    elif rect_mirar(r, vacia).collidepoint(click_pos):
                        MC.abrir_ficha(estado, j, club, f"Precio {B._dinero(N.precio_fichaje(j))}, {et}")
            if vacia:
                res = lista(estado)
            elif res and rects['fichar'].collidepoint(click_pos):
                destino = _negociar(estado, res[min(f['sel'], len(res) - 1)])
                if destino:
                    estado['texto_activo'] = False
                    return destino
            elif res and rects['prestamo'].collidepoint(click_pos):      # pedir a préstamo
                j, club, _et = res[min(f['sel'], len(res) - 1)]
                if club is None:
                    _mensaje(estado, "Un agente libre no se pide a préstamo: fíchalo.", 'rojo')
                else:
                    estado['texto_activo'] = False
                    return N.iniciar_negociacion(estado, j, club, 'prestamo', 'favoritos_screen')
            elif res and rects['ficha'].collidepoint(click_pos):
                estado['ficha_mercado'] = True
            elif res and rects['favorito'].collidepoint(click_pos):
                estado.pop('ficha_mercado', None)        # el que se veía ya no está en la lista
                _quitar(estado, res[min(f['sel'], len(res) - 1)])
                res = lista(estado)
            else:
                for i in range(FILAS_VISIBLES * COLUMNAS):
                    k = f['scroll'] * COLUMNAS + i
                    if k < len(res) and rect_tarjeta(i).collidepoint(click_pos):
                        if k == f['sel']:                # otro clic en el elegido: su ficha
                            estado['ficha_mercado'] = True
                        f['sel'] = k

        f['sel'] = max(0, min(f['sel'], len(res) - 1))
        fila = f['sel'] // COLUMNAS
        f['scroll'] = max(fila - FILAS_VISIBLES + 1, min(f['scroll'], fila))
        f['scroll'] = max(0, min(f['scroll'], _filas(len(res)) - FILAS_VISIBLES))

        # --- Dibujo ---
        MC.cabecera(screen, estado, 'favoritos_screen', mouse_pos, R_VOLVER)
        item, vacia = None, not N._favs(estado)
        if vacia:
            _dibujar_propuestas(screen, estado, mouse_pos)
        else:
            total = len(N._favs(estado))
            navegacion.registrar(R_NOMBRE, campo='texto', ok_enter=True)
            M.campo(screen, R_NOMBRE, f['nombre'], f['texto_activo'], "Buscar entre tus favoritos...", registrar=False)
            M.texto(screen, f"{total} en la mira", (R_NOMBRE.right + 18, R_NOMBRE.centery), 30, 'titulo', M.PAPEL, 'midleft')
            M.texto(screen, _resumen(estado, res), (R_LISTA.right, R_NOMBRE.centery), 19, 'negrita', MC.AZUL_CLARO, 'midright', 640)
            for i, x in enumerate(res[f['scroll'] * COLUMNAS:(f['scroll'] + FILAS_VISIBLES) * COLUMNAS]):
                k, r = f['scroll'] * COLUMNAS + i, rect_tarjeta(i)
                navegacion.registrar(r, x[0].apellido, fila='favoritos', sel=k == f['sel'], primera=k < COLUMNAS,
                                     ultima=k // COLUMNAS == (len(res) - 1) // COLUMNAS, enter=True)
                _dibujar_tarjeta(screen, r, estado, x, k == f['sel'], r.collidepoint(mouse_pos))
            if hay_huecos(estado):
                _dibujar_propuestas(screen, estado, mouse_pos, False)
            M.deslizador(screen, (1264, R_LISTA.y, 6, R_LISTA.height), f['scroll'], FILAS_VISIBLES, _filas(len(res)), R_LISTA,
                         lambda n: _rodar(f, n, len(res)))
            if not res:
                M.texto(screen, "Ese nombre no está ni en tu lista negra", (640, 340), 46, 'titulo', M.PAPEL, 'center', 1100)
                M.texto(screen, "Borra la búsqueda para ver a todos los que sigues.", (640, 390), 21, 'negrita', MC.AZUL_CLARO, 'center')
            item = res[f['sel']] if res else None
            if item:
                _dibujar_pie(screen, estado, item, mouse_pos)

        if estado.get('ficha_mercado') is True:
            B.dibujar_ficha_grande(screen, estado, item, mouse_pos)
        else:
            MC.dibujar_ficha(screen, estado, mouse_pos)

        msg = estado.get('fav_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (M.ANCHO // 2, 612), msg[2] == 'rojo')
        return None
    except Exception as e:
        logger.error(f"Error en favoritos_screen: {e}", exc_info=True)
        estado['texto_activo'] = False
        return 'league_screen'
