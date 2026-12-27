# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — NEGOCIAR: buscador de jugadores (Pygame)
Busca en todas las ligas vivas y los agentes libres por nombre, puesto, liga, edad, media, potencial y precio. A la izquierda,
los filtros (cada uno puesto es una nota que se quita con un toque) y la lista; a la derecha manda el elegido: su expediente con la
cara sobre el color de su club, el precio contra tu caja y el cara a cara con tu titular.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import negociacion as N
from alpha_football.cantera_vida import pot_texto
from alpha_football.posiciones import PUESTOS, puesto_de, secundarios_de
from alpha_football.ui import explicaciones as EXP, ficha_jugador as FJ, manga as M, mercado_comun as MC, mundo, navegacion

logger = logging.getLogger(__name__)

LINEAS = (('POR', "ARQUEROS"), ('DEF', "DEFENSAS"), ('MED', "MEDIOS"), ('DEL', "DELANTEROS"))   # la línea entera o un puesto exacto
NOMBRE_ORDEN = {'ovr': "MEDIA", 'pot': "POTENCIAL", 'edad': "EDAD", 'precio': "PRECIO"}
# v3.6.0: filtros min/max (un máximo en 0/None = sin tope) + solo agentes libres + en oferta
FILTROS_BASE = {'nombre': '', 'pos': 'TODAS', 'liga': 'TODAS', 'edad_min': 16, 'edad_max': 40,
                'media_min': 0, 'media_max': 99, 'pot_min': 0, 'pot_max': 99,
                'precio_min': 0, 'precio_max': None, 'solo_libres': False, 'solo_ofertas': False}

# v3.6.0: overlay de filtros (760×420 centrado) y botones de la barra de filtros
R_FILTROS = pygame.Rect(294, 156, 118, 36)
R_SOLO_LIBRES = pygame.Rect(418, 156, 132, 36)
R_EN_OFERTA = pygame.Rect(556, 156, 128, 36)
R_OVERLAY = pygame.Rect(260, 150, 760, 420)
Y_FICHAS = 198                                   # la línea de fichas quitables
FILAS_FILTRO = [("EDAD", 'edad', 1), ("MEDIA", 'media', 1), ("POTENCIAL", 'pot', 1), ("PRECIO", 'precio', 500_000)]
CAMPOS = [f"{base}_{lado}" for _t, base, _p in FILAS_FILTRO for lado in ('min', 'max')]
R_POS_F = pygame.Rect(430, 414, 256, 36)
R_LIGA_F = pygame.Rect(720, 414, 256, 36)
R_LIMPIAR = pygame.Rect(430, 504, 256, 48)
R_APLICAR = pygame.Rect(720, 504, 256, 48)


def rect_campo(clave: str) -> pygame.Rect:
    """v3.6.0: caja tecleable del campo `clave` ('edad_min', 'precio_max'...) en el overlay."""
    base, lado = clave.rsplit('_', 1)
    fila = next((i for i, (_t, b, _p) in enumerate(FILAS_FILTRO) if b == base), 0)
    x = 468 if lado == 'min' else 758
    return pygame.Rect(x, 214 + fila * 50, 180, 36)


def _rect_paso(clave: str, paso: int) -> pygame.Rect:
    """Botón − (paso -1) o + (paso 1) junto a la caja del campo."""
    r = rect_campo(clave)
    return pygame.Rect(r.x - 38, r.y, 34, 36) if paso < 0 else pygame.Rect(r.right + 4, r.y, 34, 36)


R_LISTA = pygame.Rect(24, 230, 660, 462)
R_FICHA = pygame.Rect(706, 116, 550, 580)     # el expediente del elegido
R_FOTO = pygame.Rect(706, 116, 550, 236)      # arriba: la foto y las cifras
FILA_Y0, FILA_H = 260, 54
FILAS_VISIBLES = (R_LISTA.bottom - FILA_Y0) // FILA_H
# (título, x, ancla): los números van centrados en su casilla y el precio alineado a la derecha
COLUMNAS = [("JUGADOR", 92, 'midleft'), ("PUESTO", 362, 'center'), ("EDAD", 421, 'center'), ("MEDIA", 487, 'center'),
            ("TECHO", 557, 'center'), ("PRECIO", R_LISTA.right - 20, 'midright')]
ANCHOS = [240, 48, 36, 52, 48, 78]
ORDEN_COLUMNA = {'edad': 2, 'ovr': 3, 'pot': 4, 'precio': 5}      # las columnas que ordenan con un clic


def _rect_orden(orden: str) -> pygame.Rect:
    i = ORDEN_COLUMNA[orden]
    x, ancho = COLUMNAS[i][1], ANCHOS[i]
    izq = x - ancho // 2 - 7 if COLUMNAS[i][2] == 'center' else x - ancho
    return pygame.Rect(izq, R_LISTA.y, ancho + 14 if COLUMNAS[i][2] == 'center' else ancho + 6, FILA_Y0 - R_LISTA.y - 2)


R_PUESTOS = pygame.Rect(180, 196, 560, 254)      # la lista de puestos que abre el botón PUESTO


def rects_puestos() -> dict:
    """Los botones de la lista: TODAS, las cuatro líneas y los puestos exactos."""
    r = {'TODAS': pygame.Rect(R_PUESTOS.right - 130, R_PUESTOS.y + 8, 116, 34)}
    for n, (linea, _t) in enumerate(LINEAS):
        y = R_PUESTOS.y + 60 + n * 47
        r[linea] = pygame.Rect(R_PUESTOS.x + 14, y, 136, 38)
        if linea != 'POR':
            for k, p in enumerate(p for p, (_n, li) in PUESTOS.items() if li == linea):
                r[p] = pygame.Rect(R_PUESTOS.x + 162 + k * 77, y, 70, 38)
    return r


def _manejar_puestos(b: dict, filtros: dict, teclas: list, click_pos) -> bool:
    """La lista abierta se queda con todo. True si se eligió algo."""
    elegido = next((c for c, r in rects_puestos().items() if click_pos and r.collidepoint(click_pos)), None)
    if elegido:
        filtros['pos'] = elegido
    if elegido or (click_pos and not R_PUESTOS.collidepoint(click_pos)) or \
            any(ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE) for ev in teclas):
        b['puestos_abierto'] = False
    return bool(elegido)


def _dibujar_puestos(screen, actual: str, mouse_pos) -> None:
    navegacion.modal()
    mundo.hoja(screen, MC.SECCION, R_PUESTOS, mundo.MANILA)
    M.texto(screen, "¿Qué puesto buscas?", (R_PUESTOS.x + 14, R_PUESTOS.y + 28), 30, 'titulo', ancla='midleft')
    nombres = dict(LINEAS)
    for clave, r in rects_puestos().items():
        M.boton(screen, r, nombres.get(clave, clave), r.collidepoint(mouse_pos), marcado=clave == actual, px=18)


def _rects() -> dict:
    y = R_FICHA.bottom - 54
    r = {
        'volver': pygame.Rect(M.R_VOLVER),
        'nombre': pygame.Rect(24, 114, 320, 36), 'buscar': pygame.Rect(352, 114, 148, 36), 'limpiar': pygame.Rect(508, 114, 176, 36),
        'liga': pygame.Rect(24, 156, 124, 36), 'pos': pygame.Rect(154, 156, 134, 36),
        'fichar': pygame.Rect(R_FICHA.x + 16, y, 196, 44), 'prestamo': pygame.Rect(R_FICHA.x + 222, y, 144, 44),
        'favorito': pygame.Rect(R_FICHA.x + 376, y, 158, 44),
    }
    for orden in N.ORDENES:
        r[f'orden_{orden}'] = _rect_orden(orden)
    return r


def _rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x, FILA_Y0 + i * FILA_H, R_LISTA.width - 12, FILA_H - 4)


def _dinero(v) -> str:
    v = int(v or 0)
    return f"${v / 1_000_000:.1f}M" if v >= 1_000_000 else f"${v / 1000:.0f}K"


def _texto_campo(clave, valor) -> str:
    """v3.6.0: texto de una caja del overlay (máximos en 0/None = SIN TOPE)."""
    v = int(valor or 0) if valor != 'presupuesto' else 0
    if clave.endswith('_max') and v <= 0:
        return "SIN TOPE"
    return f"${v:,}".replace(',', '.') if clave.startswith('precio') else str(v)


def _chips(f: dict) -> list:
    """Los filtros puestos, una nota por cada uno: [(clave, texto)]."""
    chips = []
    if f.get('nombre', '').strip():
        chips.append(('nombre', f"«{f['nombre'].strip()[:14]}»"))
    if f.get('pos', 'TODAS') != 'TODAS':
        chips.append(('pos', dict(LINEAS).get(f['pos'], f['pos']).capitalize() if f['pos'] in dict(LINEAS) else f['pos']))
    if f.get('liga', 'TODAS') != 'TODAS':
        chips.append(('liga', f['liga']))
    if f.get('solo_libres'):
        chips.append(('solo_libres', "Solo libres"))
    if f.get('solo_ofertas'):
        chips.append(('solo_ofertas', "En oferta"))
    for titulo, base, _p in FILAS_FILTRO:
        lo, hi = int(f.get(f'{base}_min', 0) or 0), f.get(f'{base}_max')
        hi = int(hi or 0) if hi != 'presupuesto' else 0
        lo_base, hi_base = int(FILTROS_BASE.get(f'{base}_min', 0) or 0), int(FILTROS_BASE.get(f'{base}_max') or 0)
        if lo != lo_base or hi != hi_base:
            fmt = _dinero if base == 'precio' else str
            rango = (f"desde {fmt(lo)}" if hi <= 0 or hi == hi_base else f"hasta {fmt(hi)}" if lo == lo_base else f"{fmt(lo)} a {fmt(hi)}")
            chips.append((base, f"{titulo.capitalize()} {rango}"))
    return chips


def _quitar_chip(f: dict, clave: str) -> None:
    if clave in FILTROS_BASE:
        f[clave] = FILTROS_BASE[clave]
    else:
        f[f'{clave}_min'], f[f'{clave}_max'] = FILTROS_BASE[f'{clave}_min'], FILTROS_BASE[f'{clave}_max']


def _rects_chips(f: dict) -> list:
    """[(clave, texto, rect)] en una sola línea; si no caben todas, la última («+2») abre los filtros."""
    x, r, chips = 24, [], _chips(f)
    for i, (clave, t) in enumerate(chips):
        ancho = M.fuente(16, 'negrita').size(t)[0] + 40
        if x + ancho > (560 if i == len(chips) - 1 else 510):
            r.append(('mas', f"+{len(chips) - i}", pygame.Rect(x, Y_FICHAS, 38, 26)))
            break
        r.append((clave, t, pygame.Rect(x, Y_FICHAS, ancho, 26)))
        x += ancho + 8
    return r


def _manejar_overlay(estado, b, eventos_teclado: list, click_pos) -> bool:
    """v3.6.0: eventos del overlay de filtros (consume todo). Devuelve True si hay que recalcular."""
    d = b.setdefault('borrador', dict(b['filtros']))
    campo = b.get('campo')

    def cerrar():
        estado['filtros_abierto'] = b['puestos_abierto'] = False
        estado.pop('texto_activo', None)
        b.pop('borrador', None); b.pop('campo', None); b.pop('campo_nuevo', None)

    def aplicar():
        b['filtros'].update(d)
        b['buscado'], b['sel'], b['scroll'] = True, 0, 0
        cerrar()

    if b.get('puestos_abierto'):
        _manejar_puestos(b, d, eventos_teclado, click_pos)
        return False
    for ev in eventos_teclado:
        if ev.key == pygame.K_ESCAPE:
            cerrar()
            return False
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            aplicar()
            return True
        if ev.key == pygame.K_TAB:
            i = CAMPOS.index(campo) if campo in CAMPOS else -1
            b['campo'] = campo = CAMPOS[(i + 1) % len(CAMPOS)]
            b['campo_nuevo'] = True
        elif campo in CAMPOS and (ev.key == pygame.K_BACKSPACE or (ev.unicode or '').isdigit()):
            try:
                from alpha_football.ui.entrada_monto import editar_valor
                v = d.get(campo)
                v = 0 if v in (None, 'presupuesto') else int(v)
                if b.get('campo_nuevo') and (ev.unicode or '').isdigit():
                    v = 0                                      # el primer dígito reemplaza el valor
                d[campo] = editar_valor(v, ev)
                b['campo_nuevo'] = False
            except Exception as e:
                logger.error(f"No se pudo editar el filtro {campo}: {e}")

    if click_pos:
        if R_APLICAR.collidepoint(click_pos):
            aplicar()
            return True
        if R_LIMPIAR.collidepoint(click_pos):
            nombre, libres, ofertas = d.get('nombre', ''), d.get('solo_libres', False), d.get('solo_ofertas', False)
            d.clear(); d.update(FILTROS_BASE)
            d['nombre'], d['solo_libres'], d['solo_ofertas'] = nombre, libres, ofertas
            b['campo'] = None
        elif R_POS_F.collidepoint(click_pos):
            b['puestos_abierto'] = True
        elif R_LIGA_F.collidepoint(click_pos):
            d['liga'] = _ciclar(_ligas(estado), d.get('liga', 'TODAS'), 1)
        elif not R_OVERLAY.collidepoint(click_pos):
            cerrar()                                   # clic fuera = cerrar sin aplicar
        else:
            b['campo'] = None
            for clave in CAMPOS:
                paso = next((_p for _t, base, _p in FILAS_FILTRO if clave.startswith(base + '_')), 1)
                if rect_campo(clave).collidepoint(click_pos):
                    b['campo'], b['campo_nuevo'] = clave, True
                for signo in (-1, 1):
                    if _rect_paso(clave, signo).collidepoint(click_pos):
                        v = d.get(clave)
                        v = 0 if v in (None, 'presupuesto') else int(v)
                        d[clave] = max(0, v + signo * paso)
                        b['campo'] = clave
    return False


def _dibujar_overlay(screen, estado, b, mouse_pos) -> None:
    """La hoja de filtros sobre el buscador."""
    navegacion.modal()
    d = b.get('borrador') or b['filtros']
    M.velo(screen, 150)
    r = mundo.carpeta(screen, MC.SECCION, R_OVERLAY, "¿A quién buscas?")
    M.texto(screen, "desde", (rect_campo('edad_min').centerx, r.y + 40), 18, 'negrita', ancla='center')
    M.texto(screen, "hasta", (rect_campo('edad_max').centerx, r.y + 40), 18, 'negrita', ancla='center')
    for titulo, base, _p in FILAS_FILTRO:
        M.texto(screen, titulo.capitalize(), (r.x + 28, rect_campo(f'{base}_min').centery), 26, 'titulo', ancla='midleft')
        puesto = any(int(d.get(f'{base}_{k}') or 0) != int(FILTROS_BASE[f'{base}_{k}'] or 0) for k in ('min', 'max') if d.get(f'{base}_{k}') != 'presupuesto')
        if puesto:
            pygame.draw.rect(screen, M.ROJO, (r.x, rect_campo(f'{base}_min').y, 8, 36))
        for lado in ('min', 'max'):
            clave = f'{base}_{lado}'
            for signo, txt in ((-1, '−'), (1, '+')):
                rp = _rect_paso(clave, signo)
                M.boton(screen, rp, txt, rp.collidepoint(mouse_pos))
            caja, activo = rect_campo(clave), b.get('campo') == clave
            navegacion.registrar(caja, campo='num')
            pygame.draw.rect(screen, M.PAPEL, caja)
            pygame.draw.rect(screen, M.ROJO if activo else M.TINTA, caja, 3 if activo else 2)
            cursor = "|" if activo and (pygame.time.get_ticks() // 500) % 2 == 0 else ""
            M.texto(screen, _texto_campo(clave, d.get(clave)) + cursor, caja.center, 20, 'negrita', ancla='center', ancho=caja.width - 12)
    M.texto(screen, "Puesto y liga", (r.x + 28, R_POS_F.centery), 26, 'titulo', ancla='midleft', ancho=128)
    pos, liga = d.get('pos', 'TODAS'), d.get('liga', 'TODAS')
    M.boton(screen, R_POS_F, f"{dict(LINEAS).get(pos, pos)} ▼", R_POS_F.collidepoint(mouse_pos), marcado=pos != 'TODAS')
    M.boton(screen, R_LIGA_F, f"LIGA: {liga}", R_LIGA_F.collidepoint(mouse_pos), marcado=liga != 'TODAS')
    M.texto(screen, "Toca una casilla y escribe. Tab pasa a la siguiente, Enter busca y Esc cierra sin cambiar nada.", (r.x + 28, 478), 17,
            'texto', ancla='midleft', ancho=r.width - 56)
    M.boton(screen, R_LIMPIAR, "LIMPIAR", R_LIMPIAR.collidepoint(mouse_pos))
    M.boton(screen, R_APLICAR, "APLICAR (Enter)", R_APLICAR.collidepoint(mouse_pos), principal=True)


def _ligas(estado) -> list:
    etiquetas = sorted({et for _j, _c, et in N.pool_buscador(estado)})
    return ['TODAS'] + etiquetas


def _estado_busq(estado) -> dict:
    b = estado.get('busq')
    if not isinstance(b, dict):
        b = estado['busq'] = {'filtros': dict(FILTROS_BASE), 'buscado': False, 'orden': 'ovr',
                              'desc': True, 'sel': 0, 'scroll': 0, 'texto_activo': False}
    return b


def _actualizar(estado) -> None:
    """Recalcula la lista: los mejores si no se buscó; si no, filtros + orden."""
    b = _estado_busq(estado)
    pool = N.pool_buscador(estado)
    if not b['buscado']:
        res = N.mejores(pool)
    else:
        f = dict(b['filtros'])
        if f.get('precio_max') == 'presupuesto':
            f['precio_max'] = int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0)
        res = N.ordenar(N.filtrar(pool, f), b['orden'], b['desc'])
    estado['busq_resultados'] = res
    b['sel'] = min(b['sel'], max(0, len(res) - 1))
    b['scroll'] = min(b['scroll'], max(0, len(res) - FILAS_VISIBLES))


def _mensaje(estado, texto, color='verde') -> None:
    estado['busq_msg'] = (texto, pygame.time.get_ticks() + 3000, color)


def _sin_uno(estado: dict, f: dict) -> list:
    """Cuando no sale nadie: [(filtro, texto, cuántos saldrían sin él)], del que más estorba al que menos."""
    clave = tuple(sorted((k, str(v)) for k, v in f.items()))
    cache = estado.get('_busq_sin_uno')
    if not cache or cache[0] != clave:
        pool, r = N.pool_buscador(estado), []
        for c, t in _chips(f):
            g = dict(f)
            _quitar_chip(g, c)
            r.append((c, t, len(N.filtrar(pool, g))))
        cache = estado['_busq_sin_uno'] = (clave, sorted(r, key=lambda x: -x[2]))
    return cache[1]


def rects_sin_uno() -> list:
    return [pygame.Rect(R_LISTA.x, FILA_Y0 + 72 + i * 58, R_LISTA.width - 12, 46) for i in range(6)]


def _abrir_filtros(estado: dict, b: dict) -> None:
    estado['filtros_abierto'] = estado['texto_activo'] = True
    b['borrador'], b['campo'] = dict(FILTROS_BASE, **b['filtros']), None


def _ciclar(lista, valor, paso):
    i = lista.index(valor) if valor in lista else 0
    return lista[(i + paso) % len(lista)]


def rect_ver_ficha() -> pygame.Rect:
    """La foto y las cifras del expediente: un clic abre la ficha grande."""
    return pygame.Rect(R_FOTO)


def _acciones_ficha(estado: dict, item) -> list:
    """Botones de la ficha grande; las claves son las de los botones de la pantalla."""
    j, club, _et = item
    return [('fichar', "FICHAR", None), ('prestamo', "PRÉSTAMO" if club is not None else "ES LIBRE", None),
            ('favorito', "QUITAR DE FAVORITOS (F)" if N.es_favorito(estado, j) else "A FAVORITOS (F)", pygame.K_f),
            ('cerrar', "CERRAR (Esc)", None)]


def atender_ficha(estado: dict, item, teclas: list, click, rects: Optional[dict] = None):
    """Con la ficha grande abierta: el clic que equivale al botón pulsado (None si no hay nada que hacer). `rects`: los de la pantalla."""
    clave = FJ.accion_ventana(_acciones_ficha(estado, item), teclas, click) if item is not None else 'cerrar'
    if clave != 'favorito' and clave is not None:
        estado.pop('ficha_mercado', None)
    return (rects or _rects())[clave].center if clave in ('fichar', 'prestamo', 'favorito') else None


def dibujar_ficha_grande(screen, estado: dict, item, mouse_pos) -> None:
    """La ficha completa del jugador elegido, encima de la lista."""
    if item is None:
        estado.pop('ficha_mercado', None)
        return
    j, club, etiqueta = item
    from alpha_football import rebajas as REB
    reb = REB.info_rebaja(j)
    estado_txt = (f"OFERTA −{reb['pct']}%: {_dinero(reb['ahora'])} (antes {_dinero(reb['antes'])})"
                  if reb else f"Precio {_dinero(N.precio_fichaje(j))}, {etiqueta}")
    FJ.dibujar_ventana(screen, j, _acciones_ficha(estado, item), mouse_pos,
                       estado_txt, None, club or "Agente libre")


def _trato(estado, j, club) -> dict:
    """Lo que pide y si querría venir ('texto', 'quiere', 'sueldo') y qué impide ficharlo ('pega'); se recuerda mientras no cambie tu club."""
    mi = estado.get('mi_equipo')
    clave = (id(j), id(club), len(getattr(mi, 'jugadores', [])), estado.get('temporada'), getattr(mi, 'balance', 0),
             getattr(estado.get('liga'), 'jornada_actual', 0))
    if (estado.get('_opinion') or (None,))[0] != clave:
        r = {'texto': '', 'quiere': True, 'sueldo': 0, 'pega': ''}
        try:
            from alpha_football.voluntad import opinion
            op = opinion(estado, j, club)
            r.update(texto=op['texto'], quiere=op['quiere'], sueldo=N.salario_pedido(j, 'fichaje', 2.0, estado=estado, club=club))
        except Exception as e:
            logger.error(f"No se pudo calcular el sueldo que pide: {e}")
        try:
            from alpha_football.market import puede_fichar
            ok, motivo = puede_fichar(mi, j, N.precio_fichaje(j))
            r['pega'] = '' if ok else motivo
        except Exception as e:
            logger.error(f"No se pudo saber si lo puedes fichar: {e}")
        estado['_opinion'] = (clave, r)
    return estado['_opinion'][1]


def _barra_precio(screen, r: pygame.Rect, precio: int, caja: int) -> None:
    """Tu caja en celeste y, encima, lo que se lleva; lo que no te alcanza, en rojo rayado."""
    tope = max(precio, caja, 1)
    tuyo, suyo = round(r.width * max(0, caja) / tope), max(3, round(r.width * precio / tope)) if precio else 0
    pygame.draw.rect(screen, M.PISTA, r)
    pygame.draw.rect(screen, MC.CELESTE, (r.x, r.y, tuyo, r.height))
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, min(tuyo, suyo), r.height))
    if suyo > tuyo:
        falta = pygame.Rect(r.x + tuyo, r.y, suyo - tuyo, r.height)
        pygame.draw.rect(screen, M.ROJO, falta)
        M.rayas(screen, falta, (224, 90, 112))
        pygame.draw.rect(screen, M.PAPEL, (falta.x - 1, r.y - 4, 3, r.height + 8))


ATRIBUTOS = (('ataque', "Ataque"), ('defensa', "Defensa"), ('fisico', "Físico"), ('tecnica', "Técnica"), ('mental', "Mental"))


def cara_a_cara(screen, r: pygame.Rect, estado: dict, j, club) -> None:
    """Él contra tu titular de ese puesto: las dos caras y, en medio, atributo por atributo."""
    t = MC.titular_de(estado, j)
    delta = MC.comparacion(estado, j)[1]
    xc, foto = r.centerx, pygame.Rect(r.x, r.y + 36, 88, r.height - 58)
    otra = foto.move(r.width - foto.width, 0)
    if t is None:
        M.texto(screen, "Nadie ocupa su puesto: llega y juega", (xc, r.y + 14), 26, 'titulo', ancla='center', ancho=r.width)
    else:
        nombre = t.apellido or t.nombre
        frase = f"{delta:+d} de media sobre {nombre}" if delta else f"Igual de bueno que {nombre}"
        M.texto(screen, frase, (xc, r.y + 14), 28, 'titulo', M.ROJO if delta < 0 else M.TINTA, 'center', r.width, 20)
    MC.cara(screen, foto, estado, j, club, 1.45)
    MC.cara(screen, otra, estado, t, estado.get('mi_equipo'), 1.45)
    MC.nombre(screen, j.apellido or j.nombre, (foto.centerx, foto.bottom + 11), 16, 'negrita', ancla='center', ancho=foto.width + 14)
    M.texto(screen, (t.apellido or t.nombre) if t else "Vacante", (otra.centerx, foto.bottom + 11), 16, 'negrita', ancla='center', ancho=foto.width + 14)
    ancho, paso = 86, foto.height // len(ATRIBUTOS)
    for i, (a, nombre) in enumerate(ATRIBUTOS):
        y = foto.y + paso // 2 + i * paso + 1
        suyo, mio = int(getattr(j, a, 0) or 0), int(getattr(t, a, 0) or 0) if t else 0
        M.texto(screen, nombre, (xc, y), 17, 'negrita', ancla='center')
        for v, lado, gana in ((suyo, -1, suyo >= mio), (mio, 1, mio >= suyo)):
            if lado > 0 and t is None:
                continue
            pista = pygame.Rect(xc - 38 - ancho if lado < 0 else xc + 38, y - 6, ancho, 12)
            pygame.draw.rect(screen, M.TONO, pista)
            w = round(ancho * v / 99)
            pygame.draw.rect(screen, (M.TINTA if lado < 0 else MC.AZUL) if gana else M.PISTA, (pista.right - w if lado < 0 else pista.x, pista.y, w, 12))
            M.texto(screen, v, (pista.x - 8 if lado < 0 else pista.right + 8, y), 18, 'negrita' if gana else 'texto', M.TINTA if gana else M.GRIS,
                    'midright' if lado < 0 else 'midleft')


def _donde(club, etiqueta: str, ancho: int, estilo: str) -> str:
    """«Club, liga»; si no caben los dos, el club."""
    if club is None:
        return "Agente libre"
    t = f"{club.nombre}, {etiqueta}"
    return t if M.fuente(MC.minimo(), estilo).size(t)[0] <= ancho else club.nombre


def _dibujar_expediente(screen, estado, item, mouse_pos) -> None:
    """El elegido: la foto sobre el color de su club, sus cifras, el precio contra tu caja y el cara a cara con tu titular."""
    if item is None:
        r = mundo.hoja(screen, MC.SECCION, R_FICHA, mundo.MANILA)
        MC.escena_ojeador(screen, estado, r, 60, 330)
        M.texto(screen, "Aquí no hay ni el aguatero", (r.centerx, r.y + 420), 40, 'titulo', ancla='center', ancho=r.width - 40)
        M.texto(screen, "Quita alguna nota de la izquierda o pulsa LIMPIAR.", (r.centerx, r.y + 462), 20, 'negrita', ancla='center', ancho=r.width - 40)
        return
    j, club, etiqueta = item
    mi, rects, r = estado.get('mi_equipo'), _rects(), R_FOTO
    mundo.hoja(screen, MC.SECCION, R_FICHA)
    k = MC.entrada(estado, 'expediente', id(j))
    MC.cara(screen, (r.x, r.y, 290, r.height), estado, j, club, 1.02, round((k - 1) * 46))
    M.poligono(screen, [(r.x + 268, r.y), (r.right - 1, r.y), (r.right - 1, r.bottom - 1), (r.x + 226, r.bottom - 1)], M.TINTA)
    M.poligono(screen, [(r.x + 258, r.y), (r.x + 268, r.y), (r.x + 226, r.bottom - 1), (r.x + 216, r.bottom - 1)], M.PAPEL)
    encima = r.collidepoint(mouse_pos)
    navegacion.registrar(r, "VER FICHA")
    M.insignia(screen, club, (r.x + 38, r.y + 42), 60)
    pie = pygame.Rect(r.x, r.bottom - 30, 214, 30)
    pygame.draw.rect(screen, M.TINTA, pie)
    M.texto(screen, _donde(club, etiqueta, pie.width - 16, 'negrita'), (pie.x + 10, pie.centery), 17, 'negrita', M.PAPEL, 'midleft', pie.width - 16,
            MC.minimo())
    x, w = r.x + 284, r.right - 14 - r.x - 284
    M.etiqueta(screen, "FICHA (V)", (r.right - 12, r.y + 10), 15, M.ROJO if encima else MC.AZUL, 'topright')
    M.texto(screen, j.nombre, (x, r.y + 24), 19, 'negrita', M.GRIS_CLARO, 'midleft', w - 92)
    MC.nombre(screen, j.apellido or j.nombre, (x, r.y + 58), 46, 'titulo', M.PAPEL, 'midleft', w, 22)
    chip = pygame.Rect(x, r.y + 86, 50, 26)
    pygame.draw.rect(screen, MC.CELESTE, chip)
    M.texto(screen, puesto_de(j), chip.center, 18, 'negrita', ancla='center', ancho=46)
    EXP.registrar(chip, 'puesto')
    otros = secundarios_de(j)
    datos = ", ".join(t for t in ('/'.join(otros), f"{j.edad} años", getattr(j, 'nacionalidad', '')) if t)
    M.texto(screen, datos, (chip.right + 10, chip.centery), 17, 'negrita', M.PAPEL, 'midleft', r.right - 12 - chip.right - 10, 14)
    for i, (rotulo, valor, color) in enumerate((("media", j.overall, M.PAPEL), ("techo", pot_texto(j), MC.CELESTE))):
        xx = x - 20 + i * 134
        d = M.texto(screen, valor, (xx, r.y + 178), 104 if len(str(valor)) < 3 else 60, 'titulo', color, 'midleft', 128)
        M.texto(screen, rotulo, (xx + 2, r.bottom - 13), 17, 'negrita', color, 'midleft')
        EXP.registrar(d, 'media' if i == 0 else 'potencial')

    x, ancho, y = R_FICHA.x + 16, R_FICHA.width - 32, r.bottom
    precio, caja = N.precio_fichaje(j), int(getattr(mi, 'balance', 0) or 0)
    from alpha_football import rebajas as REB
    reb = REB.info_rebaja(j)
    if reb:
        d = M.texto(screen, _dinero(precio), (x, y + 32), 50, 'titulo', M.ROJO, 'midleft', 175)
        r_old = M.texto(screen, _dinero(reb['antes']), (d.right + 12, y + 20), 18, 'negrita', M.GRIS, 'midleft', 90)
        pygame.draw.line(screen, M.ROJO, (r_old.x - 2, r_old.centery), (r_old.right + 2, r_old.centery), 2)
        etq_r = M.etiqueta(screen, f"−{reb['pct']}%", (r_old.right + 8, y + 20), 14, M.ROJO, 'midleft')
        rest_x = etq_r.right + 10
        if x + ancho - rest_x >= 90:
            M.texto(screen, f"faltan {_dinero(precio - caja)}" if precio > caja else f"quedan {_dinero(caja - precio)}",
                    (rest_x, y + 20), 16, 'negrita', M.ROJO if precio > caja else M.TINTA, 'midleft', x + ancho - rest_x, 14)
        M.texto(screen, reb['motivo'], (d.right + 12, y + 42), 15, 'negrita', M.ROJO, 'midleft', x + ancho - d.right - 12, 14)
    else:
        d = M.texto(screen, _dinero(precio) if precio else "Gratis", (x, y + 32), 52, 'titulo', ancla='midleft', ancho=220)
        M.texto(screen, f"te faltan {_dinero(precio - caja)}" if precio > caja else f"y te quedan {_dinero(caja - precio)}", (d.right + 14, y + 34), 24,
                'negrita', M.ROJO if precio > caja else M.TINTA, 'midleft', x + ancho - d.right - 14)
    _barra_precio(screen, pygame.Rect(x, y + 58, ancho, 16), precio, caja)
    cara_a_cara(screen, pygame.Rect(x, y + 82, ancho, 156), estado, j, club)
    trato = _trato(estado, j, club)
    malo = not trato['quiere'] or (trato['pega'] and precio <= caja)
    frase = trato['pega'] if trato['pega'] and precio <= caja and trato['quiere'] else trato['texto']
    M.texto(screen, f"Pide {_dinero(trato['sueldo'])} al año. {frase}", (x, y + 263), 19, 'negrita', M.ROJO if malo else M.TINTA, 'midleft', ancho, 14)
    from alpha_football import tratos
    M.boton(screen, rects['fichar'], "CONTINUAR" if tratos.vivo(estado, j, 'fichaje') else "FICHAR", rects['fichar'].collidepoint(mouse_pos), principal=True)
    M.boton(screen, rects['prestamo'], "PRÉSTAMO" if club is not None else "ES LIBRE", rects['prestamo'].collidepoint(mouse_pos), activo=club is not None)
    f, fav = rects['favorito'], N.es_favorito(estado, j)
    M.boton(screen, f, "★ DEJAR" if fav else "☆ SEGUIR", f.collidepoint(mouse_pos), marcado=fav)


def _dibujar_lista(screen, estado: dict, res: list, sel: int, scroll: int, mouse_pos, activa: int, desc: bool) -> None:
    """Las filas del buscador: cara, escudo, cifras y precio. La elegida se estira hacia su expediente."""
    for i, (t, x, ancla) in enumerate(COLUMNAS):
        yc = R_LISTA.y + 14
        orden = next((o for o, k in ORDEN_COLUMNA.items() if k == i), None)
        encima = orden is not None and _rect_orden(orden).collidepoint(mouse_pos)
        if i == activa:
            t += ' ↓' if desc else ' ↑'
            w = M.fuente(16, 'negrita').size(t)[0]
            x0 = x if ancla == 'midleft' else x - w if ancla == 'midright' else x - w // 2
            pygame.draw.rect(screen, MC.CELESTE, (x0 - 6, yc - 12, w + 12, 24))
        M.texto(screen, t, (x, yc), 16, 'negrita', M.TINTA if i == activa else M.PAPEL if encima or orden is None else MC.AZUL_CLARO, ancla)
        if orden:
            navegacion.registrar(_rect_orden(orden), COLUMNAS[i][0])
    for i in range(FILAS_VISIBLES):
        k = scroll + i
        if k >= len(res):
            break
        j, club, etiqueta = res[k]
        fila, elegida = _rect_fila(i), k == sel
        navegacion.fila(fila, 'buscador', k, sel, len(res))
        encima, yc = fila.collidepoint(mouse_pos), fila.centery
        MC.fila_de_lista(screen, fila, elegida, encima, MC.entrada(estado, 'fila', id(j), 140) if elegida else 1)
        MC.cara(screen, (fila.x, fila.y, 56, fila.height), estado, j, club, 1.5)
        gris = (36, 56, 90) if elegida else M.GRIS
        d = MC.nombre(screen, j.nombre_completo, (COLUMNAS[0][1], yc - 11), 20, 'negrita', M.TINTA, 'midleft', 218, 15)
        if N.es_favorito(estado, j):
            dibujar_estrella(screen, (d.right + 13, yc - 11), 9, M.ROJO)
        x = COLUMNAS[0][1]
        if club is not None:
            M.insignia(screen, club, (x + 11, yc + 12), 24)
            x += 28
        M.texto(screen, _donde(club, etiqueta, 332 - x, 'texto'), (x, yc + 12), 16, 'texto', gris, 'midleft', 332 - x, MC.minimo())
        FJ.chip_puesto(screen, (COLUMNAS[1][1] - 23, yc - 13, 46, 26), puesto_de(j))
        M.texto(screen, j.edad, (COLUMNAS[2][1], yc), 20, 'negrita', M.TINTA, 'center')
        for col, valor in ((3, j.overall), (4, pot_texto(j))):
            MC.caja_media(screen, (COLUMNAS[col][1] - 25, yc - 18, 50, 36), valor, col == 3, 30)
        from alpha_football import rebajas as REB
        reb = REB.info_rebaja(j)
        if reb:
            r_old = M.texto(screen, _dinero(reb['antes']), (COLUMNAS[5][1], yc - 11), 14, 'texto', M.GRIS, 'midright', ANCHOS[5], 14)
            pygame.draw.line(screen, M.ROJO, (r_old.x - 1, r_old.centery), (r_old.right + 1, r_old.centery), 2)
            M.texto(screen, f"{_dinero(reb['ahora'])} −{reb['pct']}%", (COLUMNAS[5][1], yc + 10), 15, 'negrita', M.ROJO, 'midright', ANCHOS[5] + 24, 14)
        else:
            M.texto(screen, _dinero(N.precio_fichaje(j)), (COLUMNAS[5][1], yc), 21, 'negrita', M.TINTA, 'midright', ANCHOS[5])


def dibujar_estrella(screen, centro, radio: int, color, llena: bool = True) -> None:
    """Estrella de 5 puntas dibujada (la fuente no trae el carácter ★)."""
    import math
    cx, cy = centro
    pts = [(cx + (radio if k % 2 == 0 else radio * 0.45) * math.sin(math.pi * k / 5),
            cy - (radio if k % 2 == 0 else radio * 0.45) * math.cos(math.pi * k / 5)) for k in range(10)]
    pygame.draw.polygon(screen, color, pts, 0 if llena else 2)


def dibujar_boton_favorito(screen, r, es_fav: bool, mouse_pos) -> None:
    encima = r.collidepoint(mouse_pos)
    M.boton(screen, r, "QUITAR DE FAVORITOS" if es_fav else "AGREGAR A FAVORITOS", encima)
    dibujar_estrella(screen, (r.x + 26, r.centery), 11, M.ROJO if not encima else M.PAPEL, es_fav)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Buscador de NEGOCIAR. Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        if estado.get('mi_equipo') is None:
            return 'league_screen'
        b = _estado_busq(estado)
        # v3.9.0: H escribe (no abre la ayuda) solo mientras un campo recibe teclas: el nombre o un
        # campo del overlay de filtros con foco. Los atajos de volumen ya se suprimen en esta pantalla.
        estado['texto_activo'] = bool(b.get('texto_activo')) or bool(estado.get('filtros_abierto') and b.get('campo'))
        # Al entrar (o volver tras un rato) se recalcula: los jugadores cambian de club.
        ahora = pygame.time.get_ticks()
        if 'busq_resultados' not in estado or ahora - int(estado.get('_busq_tick', 0) or 0) > 1000:
            _actualizar(estado)
        estado['_busq_tick'] = ahora
        res = estado['busq_resultados']
        rects = _rects()
        f = b['filtros']
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        recalcular = False
        overlay = bool(estado.get('filtros_abierto'))
        puestos = bool(b.get('puestos_abierto')) and not overlay
        teclas_overlay = []
        ficha_grande = estado.get('ficha_mercado') is True and not overlay and not puestos
        teclas_ficha = []

        eventos = list(pygame.event.get())
        if not overlay and not ficha_grande and not puestos:
            destino, eventos = MC.atender(estado, 'buscador_screen', eventos)
            if destino:
                return destino
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if overlay or puestos:                       # v3.6.0: el overlay consume todo
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    click_pos = ev.pos
                elif ev.type == pygame.KEYDOWN:
                    teclas_overlay.append(ev)
                continue
            if ficha_grande:                             # la ficha grande también
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    click_pos = ev.pos
                elif ev.type == pygame.KEYDOWN:
                    teclas_ficha.append(ev.key)
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    click_pos = ev.pos
                elif ev.button in (4, 5) and R_LISTA.collidepoint(mouse_pos):
                    tope = max(0, len(estado.get('busq_resultados') or []) - FILAS_VISIBLES)
                    b['scroll'] = max(0, min(b['scroll'] + (-1 if ev.button == 4 else 1), tope))
                    # la selección acompaña a la rueda; si no, el ajuste de abajo deshace el desplazamiento
                    b['sel'] = max(b['scroll'], min(b['sel'], b['scroll'] + FILAS_VISIBLES - 1))
            elif ev.type == pygame.KEYDOWN:
                if b['texto_activo']:
                    if ev.key == pygame.K_BACKSPACE:
                        f['nombre'] = f['nombre'][:-1]
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        b['texto_activo'] = False
                        b['buscado'], recalcular = True, True
                    elif ev.key == pygame.K_ESCAPE:
                        b['texto_activo'] = False
                    elif ev.unicode and ev.unicode.isprintable() and len(f['nombre']) < 24:
                        f['nombre'] += ev.unicode
                    continue
                if ev.key == pygame.K_ESCAPE:
                    return 'league_screen'
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    b['buscado'], recalcular = True, True
                elif ev.key == pygame.K_v and res:
                    estado['ficha_mercado'] = True
                elif ev.key == pygame.K_UP:
                    b['sel'] = max(0, b['sel'] - 1)
                elif ev.key == pygame.K_DOWN:
                    b['sel'] = min(max(0, len(res) - 1), b['sel'] + 1)

        if ficha_grande:
            click_pos = atender_ficha(estado, res[b['sel']] if res else None, teclas_ficha, click_pos)
        if puestos:
            if _manejar_puestos(b, f, teclas_overlay, click_pos):
                b['buscado'], b['sel'], b['scroll'], recalcular = True, 0, 0, True
            click_pos = None
        if overlay:
            try:
                recalcular = _manejar_overlay(estado, b, teclas_overlay, click_pos)
            except Exception as e:
                logger.error(f"Error en el overlay de filtros: {e}", exc_info=True)
                estado['filtros_abierto'] = False
                estado.pop('texto_activo', None)
            click_pos = None
            f = b['filtros']

        if click_pos:
            b['texto_activo'] = rects['nombre'].collidepoint(click_pos)
            if rects['volver'].collidepoint(click_pos):
                return 'league_screen'
            if rects['buscar'].collidepoint(click_pos):
                b['buscado'], recalcular = True, True
            elif rects['limpiar'].collidepoint(click_pos):
                b['filtros'] = f = dict(FILTROS_BASE)
                b['buscado'], b['sel'], b['scroll'], recalcular = False, 0, 0, True
            elif rects['pos'].collidepoint(click_pos):
                b['puestos_abierto'] = True
            elif rects['liga'].collidepoint(click_pos):
                f['liga'] = _ciclar(_ligas(estado), f['liga'], 1)
            elif R_FILTROS.collidepoint(click_pos):          # v3.6.0
                _abrir_filtros(estado, b)
            elif any(r.collidepoint(click_pos) for _c, _t, r in _rects_chips(f)):
                clave = next(c for c, _t, r in _rects_chips(f) if r.collidepoint(click_pos))
                if clave == 'mas':
                    _abrir_filtros(estado, b)
                else:
                    _quitar_chip(f, clave)
                    b['buscado'], b['sel'], b['scroll'], recalcular = True, 0, 0, True
            elif not res and any(r.collidepoint(click_pos) for _x, r in zip(_sin_uno(estado, f), rects_sin_uno())):
                _quitar_chip(f, next(x[0] for x, r in zip(_sin_uno(estado, f), rects_sin_uno()) if r.collidepoint(click_pos)))
                b['buscado'], b['sel'], b['scroll'], recalcular = True, 0, 0, True
            elif R_SOLO_LIBRES.collidepoint(click_pos):
                f['solo_libres'] = not f.get('solo_libres', False)
                b['buscado'], b['sel'], b['scroll'], recalcular = True, 0, 0, True
            elif R_EN_OFERTA.collidepoint(click_pos):
                f['solo_ofertas'] = not f.get('solo_ofertas', False)
                b['orden'], b['desc'] = 'ovr', True
                b['buscado'], b['sel'], b['scroll'], recalcular = True, 0, 0, True
            elif rect_ver_ficha().collidepoint(click_pos) and res:
                estado['ficha_mercado'] = True
            elif rects['favorito'].collidepoint(click_pos) and res:
                j_fav = res[b['sel']][0]
                queda = N.alternar_favorito(estado, j_fav)
                _mensaje(estado, f"{j_fav.nombre_completo} {'agregado a' if queda else 'quitado de'} favoritos")
            elif rects['prestamo'].collidepoint(click_pos) and res:
                j, club, _et = res[b['sel']]
                if club is None:
                    _mensaje(estado, "Un agente libre no se pide a préstamo: fíchalo.", 'rojo')
                else:
                    return N.iniciar_negociacion(estado, j, club, 'prestamo', 'buscador_screen')
            elif rects['fichar'].collidepoint(click_pos) and res:
                # v2.9.0: fichar ya no es directo: se negocia con el club y con el jugador.
                j, club, _et = res[b['sel']]
                try:
                    from alpha_football.market import puede_fichar
                    ok, motivo = puede_fichar(estado['mi_equipo'], j, 0)
                except Exception:
                    ok, motivo = True, ""
                if ok:
                    return N.iniciar_negociacion(estado, j, club, 'fichaje', 'buscador_screen')
                _mensaje(estado, motivo, 'rojo')
            else:
                for orden in N.ORDENES:       # clic en el título de la columna: ordena
                    if rects[f'orden_{orden}'].collidepoint(click_pos):
                        b['desc'] = (not b['desc']) if b['buscado'] and b['orden'] == orden else (orden != 'edad')
                        b['orden'], b['buscado'], recalcular = orden, True, True
                for i in range(FILAS_VISIBLES):
                    if b['scroll'] + i < len(res) and _rect_fila(i).collidepoint(click_pos):
                        if b['sel'] == b['scroll'] + i:         # otro clic en el elegido: su ficha completa
                            estado['ficha_mercado'] = True
                        b['sel'] = b['scroll'] + i

        if recalcular:
            _actualizar(estado)
            res = estado['busq_resultados']
        b['sel'] = max(0, min(b['sel'], len(res) - 1))
        if b['sel'] < b['scroll']:
            b['scroll'] = b['sel']
        elif b['sel'] >= b['scroll'] + FILAS_VISIBLES:
            b['scroll'] = b['sel'] - FILAS_VISIBLES + 1
        b['scroll'] = max(0, min(b['scroll'], max(0, len(res) - FILAS_VISIBLES)))

        # --- Dibujo ---
        MC.cabecera(screen, estado, 'buscador_screen', mouse_pos, rects['volver'])

        def boton(clave_o_rect, t, **datos):
            r = pygame.Rect(clave_o_rect)
            M.boton(screen, r, t, r.collidepoint(mouse_pos), **datos)

        navegacion.registrar(rects['nombre'], campo='texto', ok_enter=True)
        M.campo(screen, rects['nombre'], f['nombre'], b['texto_activo'], "Nombre del jugador...", registrar=False)
        boton(rects['buscar'], "BUSCAR")
        chips = _rects_chips(f)
        boton(rects['limpiar'], "LIMPIAR")
        boton(rects['liga'], f"LIGA: {f['liga']}", marcado=f['liga'] != 'TODAS')
        boton(rects['pos'], f"PUESTO: {f['pos']} ▼" if f['pos'] in ('TODAS',) or f['pos'] not in dict(LINEAS) else f"{dict(LINEAS)[f['pos']]} ▼",
              marcado=f['pos'] != 'TODAS')
        boton(R_FILTROS, "FILTROS...", marcado=any(c in ('edad', 'media', 'pot', 'precio') for c, _t in _chips(f)))
        boton(R_SOLO_LIBRES, "SOLO LIBRES", marcado=bool(f.get('solo_libres', False)))
        boton(R_EN_OFERTA, "EN OFERTA", marcado=bool(f.get('solo_ofertas', False)))

        for _clave, t, r in chips:                                # cada filtro puesto, una nota amarilla
            navegacion.registrar(r, t)
            encima = r.collidepoint(mouse_pos)
            pygame.draw.rect(screen, mundo.SOMBRAS[MC.SECCION], r.move(3, 3))
            pygame.draw.rect(screen, M.ROJO if encima else mundo.NOTA, r)
            tinta = M.PAPEL if encima else M.TINTA
            M.texto(screen, t, (r.x + 10, r.centery), 16, 'negrita', tinta, 'midleft')
            if _clave != 'mas':
                M.signo(screen, '✗', pygame.Rect(r.right - 20, r.centery - 5, 10, 10), tinta)
        if not chips:
            M.texto(screen, "Sin filtros: están todos. Toca un título para ordenar." if b['buscado'] else f"Los {N.N_MEJORES} mejores del mundo. Soñar es gratis.",
                    (24, Y_FICHAS + 13), 18, 'negrita', MC.AZUL_CLARO, 'midleft', 540)
        M.texto(screen, f"{len(res)} resultado{'s' if len(res) != 1 else ''}", (R_LISTA.right, Y_FICHAS + 13), 18, 'negrita', M.PAPEL, 'midright')

        activa = ORDEN_COLUMNA[b['orden']] if b['buscado'] else ORDEN_COLUMNA['ovr']
        _dibujar_expediente(screen, estado, res[b['sel']] if res else None, mouse_pos)
        M.deslizador(screen, (R_LISTA.right - 7, FILA_Y0, 6, FILAS_VISIBLES * FILA_H - 4), b['scroll'], FILAS_VISIBLES,
                     len(res), R_LISTA,
                     lambda n: b.update(scroll=n, sel=max(n, min(b['sel'], n + FILAS_VISIBLES - 1))))
        _dibujar_lista(screen, estado, res, b['sel'], b['scroll'], mouse_pos, activa, b['desc'] if b['buscado'] else True)
        if not res:
            M.texto(screen, "Ningún crack cumple tanto requisito", (R_LISTA.x, FILA_Y0 + 34), 38, 'titulo', M.PAPEL, 'midleft', R_LISTA.width)
            for (clave, t, n), r in zip(_sin_uno(estado, f), rects_sin_uno()):
                encima = r.collidepoint(mouse_pos)
                navegacion.registrar(r, f"QUITAR {t}")
                mundo.hoja(screen, MC.SECCION, r, M.PAPEL if encima else mundo.NOTA)
                M.texto(screen, f"Sin «{t.strip('«»')}»", (r.x + 16, r.centery), 22, 'negrita', ancla='midleft', ancho=360)
                M.texto(screen, f"sale{'n' if n != 1 else ''} {n}" if n else "tampoco", (r.right - 44, r.centery), 26, 'titulo', M.TINTA if n else M.GRIS,
                        'midright')
                M.signo(screen, '✗', pygame.Rect(r.right - 30, r.centery - 7, 14, 14), M.ROJO)

        if estado.get('ficha_mercado') is True and not estado.get('filtros_abierto'):
            dibujar_ficha_grande(screen, estado, res[b['sel']] if res else None, mouse_pos)
        if estado.get('filtros_abierto'):
            _dibujar_overlay(screen, estado, b, mouse_pos)
        if b.get('puestos_abierto'):
            _dibujar_puestos(screen, (b.get('borrador') or f).get('pos', 'TODAS'), mouse_pos)

        msg = estado.get('busq_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (M.ANCHO // 2, 668), msg[2] == 'rojo')
        return None
    except Exception as e:
        logger.error(f"Error en buscador_screen: {e}", exc_info=True)
        return 'league_screen'
