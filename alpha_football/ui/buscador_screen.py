# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — NEGOCIAR: buscador de jugadores (Pygame)
v2.7.0: busca en las 10 ligas vivas y los agentes libres por nombre, posición, liga, edad,
media, potencial y precio. Sin buscar muestra los mejores; tras buscar se puede ordenar.
"""
from __future__ import annotations

from alpha_football.ui import ficha_jugador as FJ, manga as M, mercado_comun as MC, navegacion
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

from alpha_football import negociacion as N

from alpha_football.cantera_vida import pot_texto  # noqa: E402
from alpha_football.posiciones import PUESTOS, puesto_de, secundarios_de  # noqa: E402

logger = logging.getLogger(__name__)

LINEAS = (('POR', "ARQUEROS"), ('DEF', "DEFENSAS"), ('MED', "MEDIOS"), ('DEL', "DELANTEROS"))   # la línea entera o un puesto exacto
NOMBRE_ORDEN = {'ovr': "MEDIA", 'pot': "POTENCIAL", 'edad': "EDAD", 'precio': "PRECIO"}
# v3.6.0: filtros min/max (un máximo en 0/None = sin tope) + solo agentes libres
FILTROS_BASE = {'nombre': '', 'pos': 'TODAS', 'liga': 'TODAS', 'edad_min': 16, 'edad_max': 40,
                'media_min': 0, 'media_max': 99, 'pot_min': 0, 'pot_max': 99,
                'precio_min': 0, 'precio_max': None, 'solo_libres': False}

# v3.6.0: overlay de filtros (760×420 centrado) y botones de la barra de filtros
R_FILTROS = pygame.Rect(592, 104, 122, 36)
R_SOLO_LIBRES = pygame.Rect(722, 104, 190, 36)
R_OVERLAY = pygame.Rect(260, 150, 760, 420)
Y_FICHAS = 146                                   # la línea de fichas quitables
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


R_LISTA = pygame.Rect(24, 180, 832, 516)      # v3.6.0: terminan en y=696 (barra de atajos)
R_FICHA = pygame.Rect(868, 180, 388, 516)
FILA_Y0, FILA_H = 212, 40
FILAS_VISIBLES = (R_LISTA.bottom - 4 - FILA_Y0) // FILA_H
# (título, x, ancla): los números van centrados en su casilla y el precio alineado a la derecha
COLUMNAS = [("JUGADOR", 90, 'midleft'), ("POS", 352, 'center'), ("PAÍS", 384, 'midleft'), ("EDAD", 504, 'center'),
            ("MEDIA", 566, 'center'), ("TECHO", 626, 'center'), ("LIGA", 664, 'midleft'),
            ("PRECIO", R_LISTA.right - 18, 'midright')]
ANCHOS = [240, 40, 100, 36, 46, 46, 70, 92]
ORDEN_COLUMNA = {'edad': 3, 'ovr': 4, 'pot': 5, 'precio': 7}      # las columnas que ordenan con un clic


def _rect_orden(orden: str) -> pygame.Rect:
    i = ORDEN_COLUMNA[orden]
    x, ancho = COLUMNAS[i][1], ANCHOS[i]
    izq = x - ancho // 2 - 7 if COLUMNAS[i][2] == 'center' else x - ancho
    return pygame.Rect(izq, R_LISTA.y + 2, ancho + 14 if COLUMNAS[i][2] == 'center' else ancho + 6,
                       FILA_Y0 - R_LISTA.y - 4)


R_PUESTOS = pygame.Rect(282, 144, 560, 254)      # la lista de puestos que abre el botón POS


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
    M.vineta(screen, R_PUESTOS)
    M.texto(screen, "¿Qué puesto buscas?", (R_PUESTOS.x + 14, R_PUESTOS.y + 28), 30, 'titulo', ancla='midleft')
    nombres = dict(LINEAS)
    for clave, r in rects_puestos().items():
        M.boton(screen, r, nombres.get(clave, clave), r.collidepoint(mouse_pos), marcado=clave == actual, px=18)


def _rects() -> dict:
    mitad = (R_FICHA.width - 50) // 2
    r = {
        'volver': pygame.Rect(M.R_VOLVER),
        'nombre': pygame.Rect(24, 104, 250, 36),
        'pos': pygame.Rect(282, 104, 138, 36),
        'liga': pygame.Rect(428, 104, 156, 36),
        'buscar': pygame.Rect(920, 104, 130, 36),
        'limpiar': pygame.Rect(1058, 104, 110, 36),
        # préstamos: la fila se parte en FICHAR | PRÉSTAMO
        'fichar': pygame.Rect(R_FICHA.x + 20, R_FICHA.bottom - 62, mitad, 50),
        'prestamo': pygame.Rect(R_FICHA.x + 30 + mitad, R_FICHA.bottom - 62, mitad, 50),
        'favorito': pygame.Rect(R_FICHA.x + 20, R_FICHA.bottom - 116, R_FICHA.width - 40, 44),
    }
    for orden in N.ORDENES:
        r[f'orden_{orden}'] = _rect_orden(orden)
    return r


def _rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + 8, FILA_Y0 + i * FILA_H, R_LISTA.width - 22, FILA_H - 2)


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
    """Los filtros puestos, una ficha por cada uno: [(clave, texto)]."""
    chips = []
    if f.get('nombre', '').strip():
        chips.append(('nombre', f"Nombre: {f['nombre'].strip()[:14]}"))
    if f.get('pos', 'TODAS') != 'TODAS':
        chips.append(('pos', f"Posición: {f['pos']}"))
    if f.get('liga', 'TODAS') != 'TODAS':
        chips.append(('liga', f"Liga: {f['liga']}"))
    if f.get('solo_libres'):
        chips.append(('solo_libres', "Solo libres"))
    for titulo, base, _p in FILAS_FILTRO:
        lo, hi = int(f.get(f'{base}_min', 0) or 0), f.get(f'{base}_max')
        hi = int(hi or 0) if hi != 'presupuesto' else 0
        lo_base, hi_base = int(FILTROS_BASE.get(f'{base}_min', 0) or 0), int(FILTROS_BASE.get(f'{base}_max') or 0)
        if lo != lo_base or hi != hi_base:
            fmt = _dinero if base == 'precio' else str
            rango = (f"desde {fmt(lo)}" if hi <= 0 else f"hasta {fmt(hi)}" if lo == 0 else f"{fmt(lo)} a {fmt(hi)}")
            chips.append((base, f"{titulo.capitalize()}: {rango}"))
    return chips


def _quitar_chip(f: dict, clave: str) -> None:
    if clave in FILTROS_BASE:
        f[clave] = FILTROS_BASE[clave]
    else:
        f[f'{clave}_min'], f[f'{clave}_max'] = FILTROS_BASE[f'{clave}_min'], FILTROS_BASE[f'{clave}_max']


def _rects_chips(f: dict) -> list:
    """[(clave, texto, rect)] en una sola línea (las que no caben se quitan con LIMPIAR)."""
    x, r = 24, []
    for clave, t in _chips(f):
        ancho = M.fuente(16, 'negrita').size(t)[0] + 40
        if x + ancho > 1060:
            break
        r.append((clave, t, pygame.Rect(x, Y_FICHAS, ancho, 28)))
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
            nombre, libres = d.get('nombre', ''), d.get('solo_libres', False)
            d.clear(); d.update(FILTROS_BASE); d['nombre'], d['solo_libres'] = nombre, libres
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
    """v3.6.0: panel de filtros sobre el buscador."""
    navegacion.modal()
    d = b.get('borrador') or b['filtros']
    velo = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    velo.fill((0, 0, 0, 170))
    screen.blit(velo, (0, 0))
    M.vineta(screen, R_OVERLAY)
    M.titulo_bloque(screen, R_OVERLAY, "Filtros de búsqueda", "Esc cierra", 40)
    for lado, t in (('min', "MÍNIMO"), ('max', "MÁXIMO")):
        M.texto(screen, t, (rect_campo('edad_' + lado).centerx, 202), 16, 'negrita', M.GRIS, 'center')
    for titulo, base, _p in FILAS_FILTRO:
        y = rect_campo(f'{base}_min').y
        draw_text(screen, titulo, (R_OVERLAY.x + 24, y + 8), size='sm', color='blanco')
        for lado in ('min', 'max'):
            clave = f'{base}_{lado}'
            for signo, txt in ((-1, '-'), (1, '+')):
                rp = _rect_paso(clave, signo)
                draw_button(screen, rp, txt, rp.collidepoint(mouse_pos))
            caja = rect_campo(clave)
            activo = b.get('campo') == clave
            navegacion.registrar(caja, campo='num')
            pygame.draw.rect(screen, COLORS['caja'], caja)
            pygame.draw.rect(screen, COLORS['dorado'] if activo else COLORS['azul'], caja,
                             width=2 if activo else 1)
            cursor = "|" if activo and (pygame.time.get_ticks() // 500) % 2 == 0 else ""
            s = get_font('sm').render(_texto_campo(clave, d.get(clave)) + cursor, True, COLORS['blanco'])
            screen.blit(s, s.get_rect(center=caja.center))
    draw_text(screen, "POSICIÓN / LIGA", (R_OVERLAY.x + 24, R_POS_F.y + 8), size='sm', color='blanco')
    draw_button(screen, R_POS_F, f"POS: {d.get('pos', 'TODAS')} ▼", R_POS_F.collidepoint(mouse_pos))
    draw_button(screen, R_LIGA_F, f"LIGA: {d.get('liga', 'TODAS')}", R_LIGA_F.collidepoint(mouse_pos))
    draw_text(screen, "Clic en un campo y escribe (Tab siguiente) · Enter aplica · Esc cierra",
              (R_OVERLAY.x + 24, 468), size='sm', color='azul', shadow=False)
    draw_button(screen, R_LIMPIAR, "LIMPIAR", R_LIMPIAR.collidepoint(mouse_pos))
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


def _ciclar(lista, valor, paso):
    i = lista.index(valor) if valor in lista else 0
    return lista[(i + paso) % len(lista)]


def rect_ver_ficha() -> pygame.Rect:
    """La tarjeta del jugador, sin sus botones: un clic abre la ficha grande."""
    return pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.width, _rects()['favorito'].y - R_FICHA.y - 48)


def _acciones_ficha(estado: dict, item) -> list:
    """Botones de la ficha grande; las claves son las de los botones de la pantalla."""
    j, club, _et = item
    return [('fichar', "FICHAR", None), ('prestamo', "PRÉSTAMO" if club is not None else "ES LIBRE", None),
            ('favorito', "QUITAR DE FAVORITOS (F)" if N.es_favorito(estado, j) else "A FAVORITOS (F)", pygame.K_f),
            ('cerrar', "CERRAR (Esc)", None)]


def atender_ficha(estado: dict, item, teclas: list, click):
    """Con la ficha grande abierta: el clic que equivale al botón pulsado (None si no hay nada que hacer)."""
    clave = FJ.accion_ventana(_acciones_ficha(estado, item), teclas, click) if item is not None else 'cerrar'
    if clave != 'favorito' and clave is not None:
        estado.pop('ficha_mercado', None)
    return _rects()[clave].center if clave in ('fichar', 'prestamo', 'favorito') else None


def dibujar_ficha_grande(screen, estado: dict, item, mouse_pos) -> None:
    """La ficha completa del jugador elegido, encima de la lista."""
    if item is None:
        estado.pop('ficha_mercado', None)
        return
    j, club, etiqueta = item
    FJ.dibujar_ventana(screen, j, _acciones_ficha(estado, item), mouse_pos,
                       f"Precio {_dinero(N.precio_fichaje(j))}, {etiqueta}", None, club or "Agente libre")


def _opinion(estado, j, club) -> dict:
    """Si querría venir y con qué sueldo; se recuerda mientras no cambie tu plantilla."""
    from alpha_football.voluntad import opinion
    mi = estado.get('mi_equipo')
    clave = (id(j), id(club), len(getattr(mi, 'jugadores', [])), estado.get('temporada'))
    if (estado.get('_opinion') or (None,))[0] != clave:
        estado['_opinion'] = (clave, opinion(estado, j, club))
    return estado['_opinion'][1]


def _dibujar_ficha(screen, estado, item, mouse_pos, nota: tuple = None) -> None:
    """La ficha del elegido. `nota`: (rótulo, texto) de más (lo que cambió desde que lo sigues)."""
    if item is None:
        M.vineta(screen, R_FICHA)
        M.vacio(screen, R_FICHA, 'lupa', "Aquí no hay ni el aguatero.", "Afloja los filtros o pulsa LIMPIAR.")
        return
    j, club, etiqueta = item
    mi, rects = estado.get('mi_equipo'), _rects()
    M.vineta(screen, R_FICHA)
    x, y, ancho = R_FICHA.x + 16, R_FICHA.y + 14, R_FICHA.width - 32
    foto = pygame.Rect(x, y, 150, 176)
    MC.figura(screen, foto, estado, j, club)
    navegacion.registrar(rect_ver_ficha(), "VER FICHA")
    x1, w1 = foto.right + 14, R_FICHA.right - 16 - foto.right - 14
    M.texto(screen, j.nombre, (x1, y + 8), 18, 'negrita', M.GRIS, 'midleft', w1)
    M.texto(screen, j.apellido or j.nombre, (x1, y + 34), 34, 'titulo', ancla='midleft', ancho=w1, minimo=20)
    FJ.chip_puesto(screen, (x1, y + 58, 48, 24), puesto_de(j))
    otros = secundarios_de(j)
    M.texto(screen, f"{'/'.join(otros) + ', ' if otros else ''}{j.edad} años", (x1 + 58, y + 70), 18, 'negrita',
            ancla='midleft', ancho=w1 - 58)
    M.texto(screen, getattr(j, 'nacionalidad', '') or "País desconocido", (x1, y + 100), 17, ancla='midleft', ancho=w1)
    M.insignia(screen, club, (x1 + 14, y + 130), 30)
    M.texto(screen, getattr(club, 'nombre', 'Agente libre'), (x1 + (36 if club else 0), y + 124), 18, 'negrita',
            ancla='midleft', ancho=w1 - 36)
    M.texto(screen, etiqueta, (x1 + (36 if club else 0), y + 144), 15, 'texto', M.GRIS, 'midleft', w1 - 36)
    M.texto(screen, "Clic o V: ficha completa", (x1, y + 168), 14, 'texto', M.GRIS, 'midleft', w1)
    y = foto.bottom + 8
    for k, (rotulo, valor) in enumerate((("MEDIA", j.overall), ("TECHO", pot_texto(j)))):
        c = pygame.Rect(x + k * (ancho // 2 + 4), y, ancho // 2 - 4, 58)
        pygame.draw.rect(screen, M.TINTA if k == 0 else M.TONO, c)
        tinta = M.PAPEL if k == 0 else M.TINTA
        M.texto(screen, rotulo, (c.x + 12, c.centery), 17, 'negrita', tinta, 'midleft')
        M.texto(screen, valor, (c.right - 14, c.centery + 2), 46, 'titulo', tinta, 'midright')
    y += 66
    texto, delta = MC.comparacion(estado, j)
    caja = pygame.Rect(x, y, ancho, 34)
    pygame.draw.rect(screen, M.TINTA, caja, 2)
    pygame.draw.rect(screen, M.TINTA if delta > 0 else M.PISTA, (caja.x, caja.y, 8, caja.height))
    M.texto(screen, texto, (caja.centerx + 4, caja.centery), 21, 'negrita', ancla='center', ancho=ancho - 24)
    y += 46
    precio = N.precio_fichaje(j)
    caja_mi = int(getattr(mi, 'balance', 0) or 0)
    falta = precio - caja_mi
    M.texto(screen, f"Precio {_dinero(precio)}: " + (f"te faltan {_dinero(falta)}" if falta > 0 else "te alcanza"),
            (x, y), 19, 'negrita', M.ROJO if falta > 0 else M.TINTA, 'midleft', ancho)
    y += 24
    try:
        op = _opinion(estado, j, club)
        sueldo = N.salario_pedido(j, 'fichaje', 2.0)
        ls, px = M.lineas_que_caben(op['texto'], ancho, 17, 'negrita', 1 if nota else 2, 15)
        for i, ln in enumerate(ls):                       # con la nota del favorito debajo solo queda un renglón
            M.texto(screen, ln, (x, y + 21 + i * 18), px, 'negrita', M.TINTA if op['quiere'] else M.ROJO, 'midleft', ancho)
        M.texto(screen, f"Pide {_dinero(sueldo)} al año de sueldo", (x, y), 17, ancla='midleft', ancho=ancho)
    except Exception as e:
        logger.error(f"No se pudo calcular el sueldo que pide: {e}")
    y += 44
    try:
        from alpha_football.market import puede_fichar
        ok, motivo = puede_fichar(mi, j, precio)
    except Exception:
        ok, motivo = True, "OK"
    hueco = rects['favorito'].y - y - 4
    if nota:
        M.texto(screen, f"{nota[0]}: {nota[1]}", (x, y), 16, 'negrita', ancla='midleft', ancho=ancho)
    elif not ok and falta <= 0 and hueco >= 14:
        M.texto(screen, motivo, (x, y), 16, 'negrita', M.ROJO, 'midleft', ancho)
    r = rects['fichar']
    M.boton(screen, r, "FICHAR", r.collidepoint(mouse_pos), principal=True)
    rp = rects['prestamo']
    draw_button(screen, rp, "PRÉSTAMO" if club is not None else "ES LIBRE", rp.collidepoint(mouse_pos))
    dibujar_boton_favorito(screen, rects['favorito'], N.es_favorito(estado, j), mouse_pos)


def dibujar_tabla(screen, estado: dict, res: list, sel: int, scroll: int, mouse_pos, lista: str, titulos: list,
                  extra: dict = None, activa: int = None, desc: bool = True, enter: bool = False) -> None:
    """La tabla de jugadores de Negociar y Favoritos. `extra`: {id(jugador): texto} que reemplaza LIGA."""
    M.vineta(screen, R_LISTA)
    M.encabezados(screen, (R_LISTA.x, R_LISTA.y, R_LISTA.width, FILA_Y0 - R_LISTA.y),
                  [(t, c[1], c[2]) for t, c in zip(titulos, COLUMNAS)], activa, desc)
    for i in range(FILAS_VISIBLES):
        k = scroll + i
        if k >= len(res):
            break
        j, club, etiqueta = res[k]
        fila = _rect_fila(i)
        navegacion.fila(fila, lista, k, sel, len(res), **({'enter': True} if enter else {}))
        color, sec = M.franja(screen, fila, i, k == sel, fila.collidepoint(mouse_pos))
        yc = fila.centery
        M.insignia(screen, club, (52, yc), 30)
        fav = N.es_favorito(estado, j)
        d = M.texto(screen, j.nombre_completo, (COLUMNAS[0][1], yc - 8), 18, 'negrita', color, 'midleft', 222)
        if fav:
            dibujar_estrella(screen, (d.right + 10, yc - 8), 7, color)
        M.texto(screen, getattr(club, 'nombre', 'Agente libre'), (COLUMNAS[0][1], yc + 10), 14, 'texto', sec,
                'midleft', 240)
        FJ.chip_puesto(screen, (COLUMNAS[1][1] - 20, yc - 12, 40, 24), puesto_de(j))
        M.texto(screen, getattr(j, 'nacionalidad', '') or "—", (COLUMNAS[2][1], yc), 16, 'texto', color, 'midleft',
                ANCHOS[2] if extra is None else ANCHOS[2])
        M.texto(screen, j.edad, (COLUMNAS[3][1], yc), 17, 'texto', color, 'center')
        for col, valor, relleno in ((4, j.overall, True), (5, pot_texto(j), False)):
            c = pygame.Rect(COLUMNAS[col][1] - 23, yc - 16, 46, 32)
            pygame.draw.rect(screen, (M.PAPEL if k == sel else M.TINTA) if relleno else M.PAPEL, c)
            pygame.draw.rect(screen, M.TINTA, c, 2)
            M.texto(screen, valor, (c.centerx, c.centery + 1), 28, 'titulo',
                    (M.TINTA if k == sel else M.PAPEL) if relleno else M.TINTA, 'center', 42, 15)
        if extra is None:
            M.texto(screen, etiqueta, (COLUMNAS[6][1], yc), 15, 'texto', color, 'midleft', ANCHOS[6])
        else:
            M.texto(screen, extra.get(id(j), ''), (COLUMNAS[6][1], yc), 15, 'negrita', color, 'midleft', 80)
        M.texto(screen, _dinero(N.precio_fichaje(j)), (COLUMNAS[7][1], yc), 19, 'negrita', color, 'midright',
                ANCHOS[7])


def dibujar_estrella(screen, centro, radio: int, color, llena: bool = True) -> None:
    """Estrella de 5 puntas dibujada (la fuente no trae el carácter ★)."""
    import math
    cx, cy = centro
    pts = [(cx + (radio if k % 2 == 0 else radio * 0.45) * math.sin(math.pi * k / 5),
            cy - (radio if k % 2 == 0 else radio * 0.45) * math.cos(math.pi * k / 5)) for k in range(10)]
    pygame.draw.polygon(screen, color, pts, 0 if llena else 2)


def dibujar_boton_favorito(screen, r, es_fav: bool, mouse_pos) -> None:
    draw_button(screen, r, "QUITAR DE FAVORITOS" if es_fav else "AGREGAR A FAVORITOS", r.collidepoint(mouse_pos))
    dibujar_estrella(screen, (r.x + 26, r.centery), 11, COLORS['dorado'], es_fav)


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
        ficha_grande = bool(estado.get('ficha_mercado')) and not overlay and not puestos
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
                estado['filtros_abierto'] = True
                estado['texto_activo'] = True
                b['borrador'] = dict(FILTROS_BASE, **f)
                b['campo'] = None
            elif any(r.collidepoint(click_pos) for _c, _t, r in _rects_chips(f)):
                clave = next(c for c, _t, r in _rects_chips(f) if r.collidepoint(click_pos))
                _quitar_chip(f, clave)
                b['buscado'], b['sel'], b['scroll'], recalcular = True, 0, 0, True
            elif R_SOLO_LIBRES.collidepoint(click_pos):
                f['solo_libres'] = not f.get('solo_libres', False)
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
        draw_gradient_bg(screen)
        MC.cabecera(screen, estado, 'buscador_screen', mouse_pos, rects['volver'])

        caja = rects['nombre']
        navegacion.registrar(caja, campo='texto', ok_enter=True)
        M.campo(screen, caja, f['nombre'], b['texto_activo'], "Nombre del jugador...", registrar=False)
        draw_button(screen, rects['pos'], f"POS: {f['pos']} ▼", rects['pos'].collidepoint(mouse_pos))
        draw_button(screen, rects['liga'], f"LIGA: {f['liga']}", rects['liga'].collidepoint(mouse_pos))
        # v3.6.0: FILTROS (overlay) + toggle SOLO AGENTES LIBRES
        draw_button(screen, R_FILTROS, "FILTROS...", R_FILTROS.collidepoint(mouse_pos))
        libres = bool(f.get('solo_libres', False))
        M.boton(screen, R_SOLO_LIBRES, "SOLO LIBRES", R_SOLO_LIBRES.collidepoint(mouse_pos), marcado=libres)
        draw_button(screen, rects['buscar'], "BUSCAR", rects['buscar'].collidepoint(mouse_pos))
        draw_button(screen, rects['limpiar'], "LIMPIAR", rects['limpiar'].collidepoint(mouse_pos))

        chips = _rects_chips(f)
        for _clave, t, r in chips:
            navegacion.registrar(r, t)
            encima = r.collidepoint(mouse_pos)
            pygame.draw.rect(screen, M.TINTA if encima else M.TONO, r)
            tinta = M.PAPEL if encima else M.TINTA
            M.texto(screen, t, (r.x + 10, r.centery), 16, 'negrita', tinta, 'midleft')
            M.signo(screen, '✗', pygame.Rect(r.right - 20, r.centery - 5, 10, 10), tinta)
        if not chips:
            M.texto(screen, "Sin filtros: clic en MEDIA, TECHO, EDAD o PRECIO para ordenar." if b['buscado']
                    else f"Los {N.N_MEJORES} mejores del mundo. Ponle filtros y pulsa BUSCAR.",
                    (24, Y_FICHAS + 14), 17, 'texto', M.GRIS, 'midleft', 900)
        M.texto(screen, f"{len(res)} resultados", (1256, Y_FICHAS + 14), 18, 'negrita', M.TINTA, 'midright')

        activa = ORDEN_COLUMNA[b['orden']] if b['buscado'] else ORDEN_COLUMNA['ovr']
        dibujar_tabla(screen, estado, res, b['sel'], b['scroll'], mouse_pos, 'buscador', [c[0] for c in COLUMNAS],
                      activa=activa, desc=b['desc'] if b['buscado'] else True)
        for orden in N.ORDENES:
            navegacion.registrar(rects[f'orden_{orden}'], COLUMNAS[ORDEN_COLUMNA[orden]][0])
        M.deslizador(screen, (R_LISTA.right - 10, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), b['scroll'], FILAS_VISIBLES,
                     len(res), R_LISTA,
                     lambda n: b.update(scroll=n, sel=max(n, min(b['sel'], n + FILAS_VISIBLES - 1))))
        if not res:
            M.vacio(screen, R_LISTA, 'lupa', "Ningún crack cumple tanto requisito.", "Afloja los filtros o pulsa LIMPIAR.")

        _dibujar_ficha(screen, estado, res[b['sel']] if res else None, mouse_pos)
        if estado.get('ficha_mercado') and not estado.get('filtros_abierto'):
            dibujar_ficha_grande(screen, estado, res[b['sel']] if res else None, mouse_pos)
        if estado.get('filtros_abierto'):
            _dibujar_overlay(screen, estado, b, mouse_pos)
        if b.get('puestos_abierto'):
            _dibujar_puestos(screen, (b.get('borrador') or f).get('pos', 'TODAS'), mouse_pos)

        msg = estado.get('busq_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (SCREEN_W // 2, 668), msg[2] == 'rojo')
        return None
    except Exception as e:
        logger.error(f"Error en buscador_screen: {e}", exc_info=True)
        return 'league_screen'
