# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Plantilla (Pygame)
Cuatro pestañas: JUGADORES (lista ordenable y filtrable con la ficha al lado), ENTRENAMIENTO (vive en
entrenamiento_screen.py), CONTRATOS y PRÉSTAMOS. El jugador elegido es el mismo en Jugadores y Contratos.
Enter (o un clic en el ya elegido) abre la ficha grande con todas sus acciones.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football.ui import finanzas_comun as FC
from alpha_football import forma as FO, posiciones as PS, sanciones as S
from alpha_football.cantera_vida import pot_orden, pot_texto
from alpha_football.energia import texto_lesion
from alpha_football import capitan as K
from alpha_football.ui import capitan_ventana as CV, comparar, entrenamiento_screen as ENT, explicaciones as EXP, ficha_jugador as FJ
from alpha_football.ui import flecha_forma as FF, manga as M, navegacion
from alpha_football.ui.theme import draw_gradient_bg

logger = logging.getLogger(__name__)

PESTANAS = (('jugadores', "JUGADORES"), ('entrenamiento', "ENTRENAMIENTO"), ('contratos', "CONTRATOS"),
            ('prestamos', "PRÉSTAMOS"))
FILTROS = (('', "TODOS"), ('POR', "POR"), ('DEF', "DEF"), ('MED', "MED"), ('DEL', "DEL"))

# v3.6.0: claves de orden por columna ('ovr' queda como alias viejo de 'media' descendente)
ORDENES = ['pos', 'media', 'edad', 'valor', 'contrato']
CLAVES_ORDEN = ('pos', 'dorsal', 'nombre', 'media', 'pot', 'edad', 'valor', 'contrato', 'moral', 'energia', 'forma')
NOMBRE_ORDEN = {'pos': "PUESTO", 'dorsal': "DORSAL", 'nombre': "NOMBRE", 'media': "MEDIA", 'pot': "TECHO", 'edad': "EDAD",
                'valor': "VALOR", 'contrato': "CONTRATO", 'moral': "MORAL", 'energia': "ENERGÍA", 'forma': "FORMA"}
_ORDEN_POS = {'POR': 0, 'DEF': 1, 'MED': 2, 'DEL': 3}
MORAL_AL_TRANSFERIR = 5
AVISO_MS = 3500

R_CABECERA = pygame.Rect(20, 10, 1240, 42)
R_LISTA = pygame.Rect(20, 104, 820, 590)
R_FICHA = pygame.Rect(852, 104, 408, 590)
R_COMPARAR = pygame.Rect(942, 15, 162, 32)          # Jugadores y Contratos: el elegido contra otro
EXPLICA_COLUMNA = {'pos': 'puesto', 'media': 'media', 'pot': 'potencial', 'forma': 'forma', 'energia': 'energia',
                   'moral': 'moral'}
FILA_Y0 = 140
FILAS_VISIBLES = 8                                   # v0.4.18.0: 8 por página
FILA_H = 66
# (clave de orden, título, x). Clic en el encabezado ordena; otro clic invierte.
COLUMNAS = [('dorsal', "N.º", 30), ('pos', "PUESTO", 74), ('nombre', "JUGADOR", 146), ('edad', "EDAD", 352),
            ('media', "MEDIA", 402), ('pot', "TECHO", 460), ('forma', "FORMA", 520), ('energia', "ENERGÍA", 604),
            ('moral', "MORAL", 670), ('contrato', "AÑOS", 730), ('valor', "VALOR", 778)]

FILAS_CONTRATOS = 10
FILA_CONTRATO_H = 53
FILAS_PR = 10                    # filas visibles de PRÉSTAMOS (el resto con rueda o ↑↓)
FILAS_VITRINA = 7


# ════════════════════════════════════════════════════════════ sitios

def rects_pestanas() -> dict:
    return {c: pygame.Rect(20 + i * 154, 60, 148, 36) for i, (c, _t) in enumerate(PESTANAS)}


def rects_filtros() -> dict:
    return {c: pygame.Rect(720 if i == 0 else 746 + i * 56, 60, 76 if i == 0 else 52, 36)
            for i, (c, _t) in enumerate(FILTROS)}


def _rects() -> dict:
    x, w = R_FICHA.x + 14, R_FICHA.width - 28
    tercio = (w - 16) // 3
    y = R_FICHA.bottom - 136
    return {
        'orden': pygame.Rect(1036, 60, 224, 36),
        'volver': pygame.Rect(1114, 15, 134, 32),
        'prestamos': rects_pestanas()['prestamos'],
        'ficha': pygame.Rect(x, y, (w - 8) // 2, 38),
        'curso': pygame.Rect(x + (w - 8) // 2 + 8, y, (w - 8) // 2, 38),
        'renovar': pygame.Rect(x, y + 43, tercio, 38),
        'lista_prestamo': pygame.Rect(x + tercio + 8, y + 43, tercio, 38),
        'liberar': pygame.Rect(x + 2 * (tercio + 8), y + 43, tercio, 38),
        'transferible': pygame.Rect(x, y + 86, 2 * tercio + 8, 38),
        'dorsal': pygame.Rect(x + 2 * (tercio + 8), y + 86, tercio, 38),
    }


def _rects_contratos() -> dict:
    x, w = R_FICHA.x + 14, R_FICHA.width - 28
    medio = (w - 8) // 2
    return {'renovar': pygame.Rect(x, R_FICHA.bottom - 104, medio, 46),
            'transferible': pygame.Rect(x + medio + 8, R_FICHA.bottom - 104, medio, 46),
            'ficha': pygame.Rect(x, R_FICHA.bottom - 52, (w - 8) // 2, 38),
            'liberar': pygame.Rect(x + (w - 8) // 2 + 8, R_FICHA.bottom - 52, (w - 8) // 2, 38)}


def _rect_fila(i: int) -> pygame.Rect:
    """Fila visible i de la lista (0 = primera fila bajo la cabecera)."""
    return pygame.Rect(R_LISTA.x + 3, FILA_Y0 + i * FILA_H, R_LISTA.width - 14, FILA_H)


def rect_fila_contrato(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + 3, FILA_Y0 + i * FILA_CONTRATO_H, R_LISTA.width - 14, FILA_CONTRATO_H)


def rects_prestamos(n: int) -> list:
    """[(fila, botón CONCLUIR)] de cada préstamo visible."""
    out = []
    for i in range(min(n, FILAS_PR)):
        fila = rect_fila_contrato(i)
        out.append((fila, pygame.Rect(fila.right - 124, fila.y + 10, 114, 32)))
    return out


def rect_vitrina(i: int) -> pygame.Rect:
    """Botón QUITAR del jugador i de la lista de préstamo."""
    return pygame.Rect(R_FICHA.right - 108, R_FICHA.y + 128 + i * 50, 88, 32)


def rect_columna(clave: str) -> pygame.Rect:
    """v3.6.0: zona clicable del encabezado de la columna `clave` (hasta la columna siguiente)."""
    for n, (c, _t, x) in enumerate(COLUMNAS):
        if c == clave:
            x_sig = COLUMNAS[n + 1][2] if n + 1 < len(COLUMNAS) else R_LISTA.right
            return pygame.Rect(x - 4, R_LISTA.y + 5, x_sig - x - 2, FILA_Y0 - R_LISTA.y - 8)
    return pygame.Rect(0, 0, 0, 0)


# ════════════════════════════════════════════════════════════ datos

def _filas_prestamos(estado: dict) -> list:
    """[(jugador o acuerdo pendiente, texto, datos)]: los que tienes a préstamo, los tuyos cedidos y los acordados
    que esperan la ventana (estos son un dict: se pueden CANCELAR). `datos`: (situación, nombre, detalle)."""
    from alpha_football import prestamos as PR
    from alpha_football.traspasos_pendientes import texto_apertura
    filas = []
    mi = getattr(estado.get('mi_equipo'), 'nombre', None)
    # con regreso acordado, la fila del jugador pasa a ser la del acuerdo (una sola fila, con CANCELAR)
    fin = {p.get('jugador'): p for p in PR._pendientes(estado) if p.get('tipo') == 'fin'}

    def sumar(quien, situacion, nombre, *detalle):
        filas.append((quien, " · ".join((situacion, nombre) + detalle), (situacion, nombre, ", ".join(detalle))))
    for j in PR.entrantes(estado):
        p, nombre = j.prestamo, j.nombre_completo
        if nombre in fin:
            sumar(fin[nombre], "REGRESO ACORDADO", nombre, f"a {p['dueno']}", f"en {texto_apertura(estado, True)}")
        else:
            sumar(j, "A PRÉSTAMO", nombre, f"de {p['dueno']}", f"pagas {100 - p['pct_dueno']}%",
                  f"vuelve J{p['vuelve'][1]} T{p['vuelve'][0]}")
    for j, eq in PR.cedidos(estado):
        p, nombre = j.prestamo, j.nombre_completo
        if nombre in fin:
            sumar(fin[nombre], "REGRESO ACORDADO", nombre, f"desde {eq.nombre}", f"en {texto_apertura(estado, True)}")
        else:
            sumar(j, "CEDIDO", nombre, f"en {eq.nombre}", f"pagas {p['pct_dueno']}%",
                  f"vuelve J{p['vuelve'][1]} T{p['vuelve'][0]}")
    for p in PR._pendientes(estado):
        if p.get('tipo') == 'fin':
            continue
        if mi in (p.get('dueno'), p.get('club')):
            sumar(p, "ACORDADO", str(p.get('jugador')),
                  f"llega de {p['dueno']}" if p.get('club') == mi else f"se va a {p['club']}",
                  f"en {texto_apertura(estado, True)}")
    return filas


def _vitrina(estado: dict) -> list:
    """Tus jugadores en la lista de préstamo."""
    from alpha_football.prestamos import en_lista
    return [j for j in estado['mi_equipo'].jugadores if en_lista(estado, j)]


def _valor(j) -> int:
    v = int(getattr(j, 'valor', 0) or 0)
    return v if v > 0 else FJ._valor(j)


def orden_contratos(jugadores: list) -> list:
    """Índices: primero los que antes se quedan sin contrato y, entre ellos, los que más cobran."""
    return sorted(range(len(jugadores)), key=lambda i: (_num(getattr(jugadores[i], 'contrato_anios', 0)),
                                                        -_num(getattr(jugadores[i], 'salario', 0)), i))


def _filtrar(orden: list, jugadores: list, linea: str) -> list:
    return [i for i in orden if not linea or jugadores[i].posicion == linea]


def _texto_vendido(estado: dict, j) -> str:
    """'Vendido: se va el …' si ya tiene un traspaso acordado que espera la ventana."""
    try:
        from alpha_football.traspasos_pendientes import pendiente_de
        p = pendiente_de(estado, j)
        if p is not None and p.get('tipo') == 'venta':
            if p.get('fecha'):      # v0.4.13.0: la fecha manda; los acuerdos viejos conservan la jornada
                from datetime import date
                from alpha_football import calendario as CAL
                return f"Vendido: se va {CAL.texto_fecha(date.fromisoformat(p['fecha']), False)}"
            return f"Vendido: se va J{p['jornada']}"
    except Exception as e:
        logger.error(f"No se pudo leer el traspaso pendiente: {e}")
    return ""


def estados_de(estado: dict, j) -> list:
    """[(texto, ¿es malo?)]: todo lo que hay que saber de un vistazo (lesión, sanción, venta, préstamo, curso…)."""
    out = []
    if j.lesion_dias > 0:
        out.append((f"Lesión {texto_lesion(j.lesion_dias, corto=True)}", True))
    if S.sancionado_en_algo(j):
        out.append(("Sanción " + " y ".join(f"{c} {S.partidos_sancion(j, c)}" for c in ('liga', 'copa') if S.sancionado(j, c)), True))
    vendido = _texto_vendido(estado, j)
    if vendido:
        out.append((vendido, False))
    if getattr(j, 'pide_salir', False):
        out.append(("Pide salir", True))
    elif getattr(j, 'transferible', False):
        out.append(("Transferible", False))
    if getattr(j, 'prestamo', None):
        out.append(("A préstamo", False))
    else:
        try:
            from alpha_football.prestamos import en_lista
            if en_lista(estado, j):
                out.append(("Cedible", False))
        except Exception as e:
            logger.error(f"No se pudo leer la lista de préstamo: {e}")
    curso = next((c for c in ENT.E.especiales(estado) if c['jugador'] is j), None)
    if curso:
        out.append((f"Curso: {curso['texto']}", False))
    return out


def _titulares(estado: dict) -> set:
    mi = estado['mi_equipo']
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    return set(getattr(alin, 'titulares', []) or [])


def _siguiente_orden(orden_act: tuple) -> tuple:
    """v3.6.0: tecla S / botón ORDEN ciclan ORDENES (media y valor de mayor a menor)."""
    clave = orden_act[0] if orden_act[0] in ORDENES else ORDENES[-1]
    sig = ORDENES[(ORDENES.index(clave) + 1) % len(ORDENES)]
    return (sig, sig in ('media', 'valor'))


def _num(v) -> int:
    """v3.6.0: número tolerante (None/'' → 0)."""
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def normalizar_orden(orden) -> tuple:
    """v3.6.0: acepta la clave vieja (str, p. ej. 'contrato' u 'ovr') o la tupla (clave, desc)."""
    if isinstance(orden, (tuple, list)) and len(orden) == 2 and orden[0] in CLAVES_ORDEN:
        return (orden[0], bool(orden[1]))
    if orden == 'ovr':
        return ('media', True)
    return (orden, False) if orden in CLAVES_ORDEN else ('pos', False)


def ordenar_plantilla(jugadores: list, orden, desc: bool = False) -> list:
    """Índices de `jugadores` ordenados por la columna `orden` (v3.6.0: CLAVES_ORDEN, asc o desc).
    'pos' ordena por línea y luego media desc (su reversa no es exacta). Acepta las claves viejas."""
    if isinstance(orden, (tuple, list)) or orden == 'ovr':
        orden, desc = normalizar_orden(orden)
    idx = list(range(len(jugadores)))
    js = jugadores
    if orden == 'pos' or orden not in CLAVES_ORDEN:
        signo = -1 if desc else 1
        return sorted(idx, key=lambda i: (signo * _ORDEN_POS.get(js[i].posicion, 9), -_num(js[i].overall)))
    claves = {
        'dorsal': lambda j: _num(getattr(j, 'dorsal', 0)),
        'forma': lambda j: FO.NIVELES.index(FO.nivel(j)),
        'nombre': lambda j: (str(getattr(j, 'apellido', '') or '').lower(), str(getattr(j, 'nombre', '') or '').lower()),
        'media': lambda j: _num(getattr(j, 'overall', 0)),
        'pot': pot_orden,
        'edad': lambda j: _num(getattr(j, 'edad', 0)),
        'valor': lambda j: _valor(j),
        'contrato': lambda j: (_num(getattr(j, 'contrato_anios', 0)), _num(getattr(j, 'salario', 0))),
        'moral': lambda j: _num(getattr(j, 'moral', 0)),
        'energia': lambda j: _num(getattr(j, 'energia', 0)),
    }
    k = claves[orden]
    asc = sorted(idx, key=lambda i: (k(js[i]), i))
    return list(reversed(asc)) if desc else asc


def alternar_transferible(jugador) -> bool:
    """Marca/quita al jugador como transferible. Marcarlo le baja la moral. Devuelve el nuevo estado."""
    if getattr(jugador, 'prestamo', None):   # a préstamo: no se toca
        return False
    if getattr(jugador, 'pide_salir', False):   # v4.4.0: el que pide salir queda bloqueado en transferibles
        jugador.transferible = True
        return True
    nuevo = not bool(getattr(jugador, 'transferible', False))
    jugador.transferible = nuevo
    if nuevo:
        jugador.moral = max(0, int(getattr(jugador, 'moral', 70)) - MORAL_AL_TRANSFERIR)
    return nuevo


R_OVERLAY_LIB = pygame.Rect(320, 170, 640, 380)       # v0.4.27.0: confirmación de LIBERAR


def rects_overlay_liberar() -> dict:
    """v0.4.27.0: botones CONFIRMAR / CANCELAR de la ventana de liberar."""
    r = R_OVERLAY_LIB
    return {'confirmar': pygame.Rect(r.x + 40, r.bottom - 76, 270, 52),
            'cancelar': pygame.Rect(r.right - 310, r.bottom - 76, 270, 52)}


def _pedir_liberar(estado: dict, jugador) -> None:
    """v0.4.27.0: abre la ventana de confirmación con la indemnización (antes: repetir L). Si el jugador no se
    puede liberar (a préstamo, con un acuerdo), el motivo sale directo en el aviso de la ficha."""
    try:
        from alpha_football.negociacion import motivo_no_liberable
        motivo = motivo_no_liberable(estado, jugador)
    except Exception as e:
        logger.error(f"No se pudo comprobar si se puede liberar: {e}")
        motivo = None
    if motivo:
        estado['plantilla_liberar_msg'] = (motivo, 'rojo', pygame.time.get_ticks() + 4000)
        return
    estado['plantilla_liberar_sel'] = getattr(jugador, 'id', None)


def _confirmar_liberar(estado: dict, jugadores: list) -> None:
    """v0.4.27.0: CONFIRMAR en la ventana: rescinde el contrato del jugador que quedó marcado."""
    jid = estado.pop('plantilla_liberar_sel', None)
    jugador = next((j for j in jugadores if getattr(j, 'id', None) == jid), None)
    if jugador is None:
        return
    from alpha_football.negociacion import liberar_jugador
    ok, mensaje = liberar_jugador(estado, jugador)
    estado['plantilla_liberar_msg'] = (mensaje, 'verde' if ok else 'rojo', pygame.time.get_ticks() + 4000)


# ════════════════════════════════════════════════════════════ acciones

def _avisar(estado: dict, texto: str, malo: bool = False) -> None:
    estado['plantilla_msg'] = (texto, pygame.time.get_ticks() + AVISO_MS, malo)


def acciones_ficha(estado: dict, j) -> list:
    """Botones de la ficha grande de un jugador tuyo: [(clave, texto, tecla)]."""
    from alpha_football.prestamos import en_lista
    return [('renovar', "RENOVAR (R)", pygame.K_r),
            ('transferible', _texto_transferible(j, True), pygame.K_t),
            ('lista_prestamo', "EN LISTA (P)" if en_lista(estado, j) else "PRÉSTAMO (P)", pygame.K_p),
            ('curso', "CURSO (C)", pygame.K_c),
            ('capitan', "CAPITÁN (B)" if K.elegido(estado['mi_equipo']) is j else "HACER CAPITÁN (B)", pygame.K_b), ('liberar', "LIBERAR (L)", pygame.K_l), ('cerrar', "CERRAR (Esc)", None)]


def _texto_transferible(j, corto: bool = False) -> str:
    if getattr(j, 'pide_salir', False):                  # v4.4.0: bloqueado
        return "PIDE SALIR"
    if getattr(j, 'transferible', False):
        return "NO VENDER (T)" if corto else "QUITAR DE TRANSFERIBLES (T)"
    return "VENDER (T)" if corto else "PONER EN TRANSFERIBLES (T)"


def _accion(estado: dict, clave: str, jugadores: list, sel: int) -> Optional[str]:
    """Hace la acción sobre el jugador elegido; devuelve la pantalla a la que se va, si se va a alguna."""
    j = jugadores[sel]
    if clave == 'ficha':
        estado['plantilla_ficha'] = True
    elif clave == 'cerrar':
        estado.pop('plantilla_ficha', None)
    elif clave == 'transferible':
        alternar_transferible(j)
        if getattr(j, 'prestamo', None):
            _avisar(estado, "Está a préstamo: no lo puedes vender.", True)
    elif clave == 'lista_prestamo':
        from alpha_football.prestamos import alternar_lista
        alternar_lista(estado, j)
        if getattr(j, 'prestamo', None):
            _avisar(estado, "Ya está a préstamo: prestar lo prestado es feo.", True)
    elif clave == 'liberar':
        estado.pop('plantilla_ficha', None)
        _pedir_liberar(estado, j)
    elif clave == 'dorsal':
        abrir_dorsal(estado, j)
    elif clave == 'capitan':
        estado.pop('plantilla_ficha', None)
        CV.abrir(estado, j)
    elif clave == 'curso':
        estado.pop('plantilla_ficha', None)
        estado['plantilla_tab'] = 'entrenamiento'
        ENT.abrir_curso(estado, j)
    elif clave == 'renovar':
        if getattr(j, 'prestamo', None):                 # a préstamo: no se renueva
            _avisar(estado, "Su contrato es de otro club: no lo puedes renovar.", True)
            return None
        from alpha_football.negociacion import iniciar_negociacion
        estado.pop('plantilla_ficha', None)
        estado['plantilla_sel'] = sel
        return iniciar_negociacion(estado, j, None, 'renovar', 'plantilla_screen')
    return None


# ════════════════════════════════════════════════════════════ dibujo

def _de_finanzas(estado: dict, tab: str) -> bool:
    """¿Contratos se abrió desde Finanzas? Entonces lleva las pestañas de Finanzas."""
    return tab == 'contratos' and bool(estado.get('contratos_finanzas'))


def _dibujar_cabecera(screen, estado, jugadores: list, tab: str, mouse_pos) -> None:
    pygame.draw.rect(screen, M.TINTA, R_CABECERA)
    finanzas = _de_finanzas(estado, tab)
    M.tira(screen, (R_CABECERA.x + 8, R_CABECERA.y + 3, 176, 36), M.PAPEL, 14)
    M.texto(screen, "Finanzas" if finanzas else "Plantilla", (R_CABECERA.x + 96, R_CABECERA.centery + 1), 34, 'titulo', ancla='center')
    partes = [estado['mi_equipo'].nombre, f"{len(jugadores)} jugadores"]
    for n, uno, varios in ((sum(bool(getattr(j, 'transferible', False)) for j in jugadores), "transferible", "transferibles"),
                           (sum(j.lesion_dias > 0 for j in jugadores), "lesionado", "lesionados"),
                           (sum(S.sancionado_en_algo(j) for j in jugadores), "sancionado", "sancionados")):
        if n:
            partes.append(f"{n} {uno if n == 1 else varios}")
    r = _rects()['volver']
    fin = r.x
    if tab in ('jugadores', 'contratos'):
        M.boton(screen, R_COMPARAR, "COMPARAR (X)", R_COMPARAR.collidepoint(mouse_pos), px=17)
        fin = R_COMPARAR.x
    M.texto(screen, ", ".join(partes), (R_CABECERA.x + 200, R_CABECERA.centery), 19, 'negrita', M.PAPEL, 'midleft', fin - R_CABECERA.x - 220)
    M.boton(screen, r, "VOLVER", r.collidepoint(mouse_pos))
    try:
        n_pr = len(_filas_prestamos(estado))
    except Exception as e:
        logger.error(f"No se pudieron contar los préstamos: {e}")
        n_pr = 0
    if finanzas:
        FC.dibujar_pestanas(screen, 'contratos', mouse_pos)
        return
    rs = rects_pestanas()
    M.pestanas(screen, [(c, f"{t} ({n_pr})" if c == 'prestamos' and n_pr else t, rs[c]) for c, t in PESTANAS], tab, mouse_pos,
               px=17, grupo='plantilla')


def _encabezado(screen, columnas: list) -> None:
    """Títulos de una tabla sin orden: [(título, x, ancla)]."""
    for t, x, ancla in columnas:
        M.texto(screen, t, (x, R_LISTA.y + 20), 15, 'negrita', M.GRIS, ancla)
    pygame.draw.line(screen, M.TINTA, (R_LISTA.x + 3, FILA_Y0 - 2), (R_LISTA.right - 4, FILA_Y0 - 2), 2)


def _barrita(screen, x: int, y: int, valor: int, ancho: int, color, rojo: bool) -> None:
    """El número y su barra debajo (energía y moral)."""
    M.texto(screen, valor, (x, y - 9), 18, 'negrita', color, 'midleft')
    M.barra(screen, (x, y + 4, ancho, 7), valor, 100, (M.ROJO_CLARO if color == M.PAPEL else M.ROJO) if rojo else color,
            M.GRIS if color == M.PAPEL else M.PISTA)


def _dibujar_etiquetas(screen, estados: list, x: int, y: int, ancho: int, sobre_tinta: bool) -> None:
    """Los estados en etiquetas, las que quepan; si sobran, «+1»."""
    fin = x + ancho
    for n, (t, malo) in enumerate(estados):
        w = M.fuente(14, 'negrita').size(t)[0] + 12
        resto = len(estados) - n
        limite = fin - (26 if resto > 1 else 0)
        if x + w > limite:
            if n == 0:
                w = limite - x
            else:
                M.texto(screen, f"+{resto}", (x, y), 15, 'negrita', M.PAPEL if sobre_tinta else M.TINTA, 'midleft')
                return
        r = pygame.Rect(x, y - 10, w, 20)
        pygame.draw.rect(screen, M.ROJO if malo else M.PAPEL, r)
        pygame.draw.rect(screen, M.ROJO if malo else M.TINTA, r, 1)
        M.texto(screen, t, r.center, 14, 'negrita', M.PAPEL if malo else M.TINTA, 'center', w - 8, 14)
        x = r.right + 5


def _dibujar_lista(screen, estado, jugadores: list, orden: list, sel: int, scroll: int, mouse_pos) -> None:
    from alpha_football.energia import UMBRAL_ROJO
    from alpha_football.vestuario import UMBRAL_MORAL_SALIR
    M.vineta(screen, R_LISTA)
    clave_o, desc = normalizar_orden(estado['plantilla_orden'])
    for clave, titulo, x in COLUMNAS:
        r = rect_columna(clave)
        navegacion.registrar(r, titulo)
        EXP.registrar(r, EXPLICA_COLUMNA.get(clave))
        activo = clave == clave_o
        if r.collidepoint(mouse_pos):
            pygame.draw.rect(screen, M.TONO, r)
        d = M.texto(screen, titulo, (x, r.centery), 14, 'negrita', M.TINTA if activo else M.GRIS, 'midleft', r.width - (16 if activo else 4), 12)
        if activo:
            M.signo(screen, '▼' if desc else '▲', pygame.Rect(d.right + 3, r.centery - 5, 9, 9), M.TINTA)
    pygame.draw.line(screen, M.TINTA, (R_LISTA.x + 3, FILA_Y0 - 2), (R_LISTA.right - 4, FILA_Y0 - 2), 2)
    if not orden:
        M.texto(screen, "Aquí no hay nadie.", (R_LISTA.centerx, R_LISTA.centery - 18), 34, 'titulo', ancla='center')
        M.texto(screen, "Esa línea está de vacaciones: ficha a alguien o cambia el filtro.", (R_LISTA.centerx, R_LISTA.centery + 18), 18,
                color=M.GRIS, ancla='center')
        return
    titulares = _titulares(estado)
    try:   # v0.4.11.0: goles de liga + copa, con el índice calculado una vez por cuadro
        from alpha_football import competiciones as CP
        indice, club = CP.goles_copa(estado), estado['mi_equipo'].nombre

        def goles(jug):
            return CP.goles_totales(estado, jug, club, indice)
    except Exception:
        def goles(jug):
            return jug.goles
    xs = {c: x for c, _t, x in COLUMNAS}
    cap = K.de(estado['mi_equipo'])
    for i in range(min(FILAS_VISIBLES, len(orden) - scroll)):
        k = scroll + i
        idx = orden[k]
        j, r = jugadores[idx], _rect_fila(i)
        navegacion.fila(r, 'plantilla', k, orden.index(sel), len(orden), enter=True)
        color, segundo = M.fila(screen, r, idx == sel, r.collidepoint(mouse_pos))
        yc, tinta = r.centery, idx == sel
        M.texto(screen, j.dorsal or '', (xs['dorsal'] + 16, yc + 1), 32, 'titulo', color, 'center')
        FJ.chip_puesto(screen, (xs['pos'], yc - 14, 50, 28), PS.puesto_de(j))
        estados = estados_de(estado, j)
        d = M.texto(screen, j.nombre_corto, (xs['nombre'], yc - 13), 21, 'negrita' if idx in titulares else 'texto', color,
                    'midleft', 196 - (24 if j is cap else 0), 16)
        if j is cap:
            EXP.registrar(M.letra_c(screen, (d.right + 14, yc - 13)), 'capitan')
        if estados:
            _dibujar_etiquetas(screen, estados, xs['nombre'], yc + 14, 198, tinta)
        else:
            nota = float(getattr(j, 'promedio_nota', 0.0) or 0.0)
            t = (f"{j.partidos_jugados} PJ, {goles(j)} G, {getattr(j, 'asistencias', 0)} A, nota {nota:.1f}" if j.partidos_jugados
                 else "Sin partidos")
            M.texto(screen, t, (xs['nombre'], yc + 14), 16, 'texto', segundo, 'midleft', 198)
        M.texto(screen, j.edad, (xs['edad'], yc), 20, 'texto', color, 'midleft')
        M.texto(screen, j.overall, (xs['media'], yc + 1), 34, 'titulo', color, 'midleft')
        M.texto(screen, pot_texto(j), (xs['pot'], yc + 1), 26, 'titulo', segundo, 'midleft', 62, 16)
        nivel = FO.nivel(j)
        mala = nivel in ('pesima', 'mala')
        FF.poner(screen, j, (xs['forma'] + 8, yc), 18)
        M.texto(screen, FO.TEXTO[nivel].capitalize(), (xs['forma'] + 24, yc), 16, 'texto' if nivel == 'normal' else 'negrita',
                (M.ROJO_CLARO if tinta else M.ROJO) if mala else color, 'midleft', 58, 12)
        for clave_exp in EXPLICA_COLUMNA.values():
            c = next(k_ for k_, v_ in EXPLICA_COLUMNA.items() if v_ == clave_exp)
            EXP.registrar((xs[c], r.y + 8, rect_columna(c).width - 8, r.height - 16), clave_exp)
        energia, moral = _num(getattr(j, 'energia', 100)), _num(getattr(j, 'moral', 70))
        _barrita(screen, xs['energia'], yc, energia, 50, color, energia < UMBRAL_ROJO)
        _barrita(screen, xs['moral'], yc, moral, 48, color, moral < UMBRAL_MORAL_SALIR)
        anios = _num(getattr(j, 'contrato_anios', 0))
        M.texto(screen, anios, (xs['contrato'] + 10, yc), 20, 'negrita' if anios <= 1 else 'texto',
                (M.ROJO_CLARO if tinta else M.ROJO) if anios <= 1 else color, 'midleft')
        M.texto(screen, FJ.dinero_corto(_valor(j)), (r.right - 5, yc), 17, 'texto', color, 'midright', 54, 14)
    M.deslizador(screen, (R_LISTA.right - 10, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), scroll, FILAS_VISIBLES, len(orden),
                 R_LISTA, lambda n: estado.__setitem__('plantilla_scroll', n))
    M.texto(screen, f"{scroll + 1} a {min(len(orden), scroll + FILAS_VISIBLES)} de {len(orden)}. En negrita, tu once.",
            (R_LISTA.x + 12, R_LISTA.bottom - 13), 15, color=M.GRIS, ancla='midleft')


def _extras(j) -> list:
    out = [(f"Amarillas: {S.texto_amarillas(j)}", 'azul'), (f"Liderazgo: {K.liderazgo(j)} de 100 · {K.nombre_rango(j)}", 'azul')]
    p = getattr(j, 'prestamo', None)
    if p:
        out.insert(0, (f"A préstamo de {p['dueno']}, vuelve J{p['vuelve'][1]} T{p['vuelve'][0]}", 'dorado'))
    return out


def _estado_txt(estado: dict, j, titular: bool) -> str:
    return ", ".join(["Titular" if titular else "Suplente"] + [t.lower() for t, _m in estados_de(estado, j) if not t.startswith("Lesión")])


def _dibujar_ficha(screen, j, titular: bool, mouse_pos, estado: dict) -> None:
    """La tarjeta del elegido y sus acciones."""
    rs = _rects()
    FJ.dibujar_ficha(screen, R_FICHA, j, _estado_txt(estado, j, titular), _extras(j), estado['mi_equipo'], R_FICHA.bottom - rs['ficha'].y)
    from alpha_football.prestamos import en_lista
    p = getattr(j, 'prestamo', None)
    M.boton(screen, rs['ficha'], "VER FICHA", rs['ficha'].collidepoint(mouse_pos), principal=True, px=18)
    for clave, t, activo in (('curso', "CURSO (C)", True), ('renovar', "RENOVAR (R)", not p),
                             ('lista_prestamo', "A PRÉSTAMO" if p else "EN LISTA (P)" if en_lista(estado, j) else "PRÉSTAMO (P)", not p),
                             ('liberar', "LIBERAR (L)", True), ('dorsal', "DORSAL (N)", True), ('transferible', _texto_transferible(j), not p)):
        M.boton(screen, rs[clave], t, rs[clave].collidepoint(mouse_pos), activo, px=17)


def _dibujar_jugadores(screen, estado, jugadores, orden, sel, scroll, mouse_pos) -> None:
    linea = estado.get('plantilla_filtro') or ''
    for (c, t), r in zip(FILTROS, rects_filtros().values()):
        M.boton(screen, r, t, r.collidepoint(mouse_pos), marcado=c == linea, px=17)
    r = _rects()['orden']
    M.boton(screen, r, f"ORDEN: {NOMBRE_ORDEN[estado['plantilla_orden'][0]]} (S)", r.collidepoint(mouse_pos), px=17)
    _dibujar_lista(screen, estado, jugadores, orden, sel, scroll, mouse_pos)
    if orden:
        _dibujar_ficha(screen, jugadores[sel], sel in _titulares(estado), mouse_pos, estado)
    else:
        M.vineta(screen, R_FICHA, M.TONO, con_trama=True)


def _dibujar_contratos(screen, estado, jugadores, orden, sel, scroll, mouse_pos) -> None:
    from alpha_football.finanzas import masa_salarial, salario_mercado
    from alpha_football import directiva as D
    from alpha_football.vestuario import SUELDO_MINIMO_MORAL
    M.vineta(screen, R_LISTA)
    _encabezado(screen, [("PUESTO", 34, 'midleft'), ("JUGADOR", 100, 'midleft'), ("EDAD", 340, 'midleft'), ("MEDIA", 396, 'midleft'),
                         ("LE QUEDAN", 456, 'midleft'), ("SUELDO AL AÑO", 690, 'midright'), ("CLÁUSULA", 812, 'midright')])
    for i in range(min(FILAS_CONTRATOS, len(orden) - scroll)):
        k = scroll + i
        j, r = jugadores[orden[k]], rect_fila_contrato(i)
        elegido = orden[k] == sel
        navegacion.fila(r, 'contratos', k, orden.index(sel), len(orden), enter=True)
        color, segundo = M.fila(screen, r, elegido, r.collidepoint(mouse_pos))
        yc, rojo = r.centery, M.ROJO_CLARO if elegido else M.ROJO
        FJ.chip_puesto(screen, (34, yc - 13, 50, 26), PS.puesto_de(j))
        M.texto(screen, j.nombre_completo, (100, yc), 19, 'negrita', color, 'midleft', 230)
        M.texto(screen, j.edad, (340, yc), 18, 'texto', color, 'midleft')
        M.texto(screen, j.overall, (396, yc + 1), 28, 'titulo', color, 'midleft')
        anios = _num(getattr(j, 'contrato_anios', 0))
        prestado = getattr(j, 'prestamo', None)
        t = "a préstamo" if prestado else "¡se va gratis!" if anios <= 1 else f"{anios} años"
        if getattr(j, 'transferible', False) and not prestado:
            t += " · en venta"
        M.texto(screen, t, (456, yc), 18, 'negrita' if anios <= 1 and not prestado else 'texto',
                rojo if anios <= 1 and not prestado else color, 'midleft', 160)
        M.texto(screen, FC.dinero(getattr(j, 'salario', 0)), (690, yc), 19, 'texto', color, 'midright')
        M.texto(screen, FC.dinero(getattr(j, 'clausula', 0)), (812, yc), 19, 'texto', segundo, 'midright')
    M.deslizador(screen, (R_LISTA.right - 10, FILA_Y0, 6, FILAS_CONTRATOS * FILA_CONTRATO_H), scroll, FILAS_CONTRATOS, len(orden),
                 R_LISTA, lambda n: estado.__setitem__('contratos_scroll', n))
    M.texto(screen, f"{scroll + 1} a {min(len(orden), scroll + FILAS_CONTRATOS)} de {len(orden)}. Arriba, los más urgentes.",
            (R_LISTA.x + 12, R_LISTA.bottom - 12), 15, color=M.GRIS, ancla='midleft')

    j = jugadores[sel]
    M.vineta(screen, R_FICHA)
    x, derecha = R_FICHA.x + 16, R_FICHA.right - 16
    caja = pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.width, 148)
    pygame.draw.rect(screen, M.TINTA, caja)
    masa = masa_salarial(estado['mi_equipo'], estado)
    tope = int((D.definir_objetivo(estado) or {}).get('tope_salarial', 0) or 0)
    M.texto(screen, "Sueldos al año", (x, caja.y + 22), 19, 'negrita', M.PAPEL, 'midleft')
    M.texto(screen, FC.dinero(masa), (x, caja.y + 62), 50, 'titulo', M.PAPEL, 'midleft', 150)
    if tope:
        libre = tope - masa
        M.texto(screen, f"Te pasas por {FC.dinero(-libre)}" if libre < 0 else f"Libre: {FC.dinero(libre)}", (derecha, caja.y + 52),
                20, 'negrita', M.ROJO_CLARO if libre < 0 else M.PAPEL, 'midright', caja.width - 190)
        M.texto(screen, f"Tope {FC.dinero(tope)}", (derecha, caja.y + 76), 16, 'texto', M.GRIS_CLARO, 'midright')
        EXP.registrar((x, caja.y + 10, caja.width - 32, 80), 'tope_salarial')
    vencen = sum(_num(getattr(q, 'contrato_anios', 0)) <= 1 and not getattr(q, 'prestamo', None) for q in jugadores)
    M.texto(screen, (f"{vencen} se {'van' if vencen != 1 else 'va'} gratis al final de la temporada." if vencen
                                  else "Nadie termina contrato esta temporada."), (x, caja.y + 116), 17, color=M.GRIS_CLARO,
            ancla='midleft', ancho=caja.width - 32)
    y = caja.bottom + 28
    M.texto(screen, j.nombre_completo, (x, y), 32, 'titulo', ancla='midleft', ancho=derecha - x, minimo=20)
    y += 34
    anios, sueldo, mercado = _num(getattr(j, 'contrato_anios', 0)), _num(getattr(j, 'salario', 0)), salario_mercado(j)
    prestado = getattr(j, 'prestamo', None)
    for nombre, v, malo in (("Le quedan", f"{anios} año{'s' if anios != 1 else ''}", anios <= 1), ("Cobra al año", FC.dinero(sueldo), False),
                            ("Lo que vale su sueldo", FC.dinero(mercado), False), ("Cláusula", FC.dinero(getattr(j, 'clausula', 0)), False),
                            ("Media y techo", f"{j.overall} / {pot_texto(j)}", False)):
        M.texto(screen, nombre, (x, y), 18, ancla='midleft')
        M.texto(screen, v, (derecha, y), 19, 'negrita', M.ROJO if malo else M.TINTA, 'midright')
        pygame.draw.line(screen, M.PISTA, (x, y + 15), (derecha, y + 15))
        y += 32
    if prestado:
        nota, malo = f"Es de {prestado['dueno']}: del papeleo se encargan ellos.", False
    elif anios <= 1:
        nota, malo = "Si no renueva, en verano se va con las manos en los bolsillos.", True
    elif sueldo < mercado * SUELDO_MINIMO_MORAL:
        nota, malo = "Cobra muy por debajo de lo que vale: la moral le baja y ya preguntó.", True
    elif sueldo > mercado * 1.3:
        nota, malo = "Cobra de más. No se lo digas, que hoy vino contento.", False
    else:
        nota, malo = "Contrato en orden. El abogado se aburre.", False
    for k, ln in enumerate(M.lineas(nota, derecha - x, 17, 'negrita', 2)):
        M.texto(screen, ln, (x, y + k * 21), 17, 'negrita', M.ROJO if malo else M.TINTA)
    rs = _rects_contratos()
    M.boton(screen, rs['renovar'], "RENOVAR (R)", rs['renovar'].collidepoint(mouse_pos), not prestado, principal=True)
    M.boton(screen, rs['transferible'], "NO VENDER (T)" if getattr(j, 'transferible', False) else "VENDER (T)",
            rs['transferible'].collidepoint(mouse_pos), not prestado, px=19)
    EXP.registrar((x, caja.bottom + 140, derecha - x, 30), 'clausula')
    M.boton(screen, rs['ficha'], "VER FICHA", rs['ficha'].collidepoint(mouse_pos), px=18)
    M.boton(screen, rs['liberar'], "LIBERAR (L)", rs['liberar'].collidepoint(mouse_pos), px=18)


def _dibujar_prestamos(screen, estado, mouse_pos) -> None:
    M.vineta(screen, R_LISTA)
    filas = _filas_prestamos(estado)
    ini = _scroll_prestamos(estado, len(filas))
    if not filas:
        M.texto(screen, "Nadie va ni viene", (R_LISTA.centerx, R_LISTA.centery - 50), 46, 'titulo', ancla='center')
        for k, t in enumerate(("Para traer a uno: Negociaciones, busca al jugador y pulsa PRÉSTAMO.",
                               "Para ceder a uno tuyo: en Jugadores, elígelo y pulsa P. Los clubes te mandan ofertas.")):
            M.texto(screen, t, (R_LISTA.centerx, R_LISTA.centery + k * 26), 18, color=M.GRIS, ancla='center')
    else:
        _encabezado(screen, [("SITUACIÓN", 34, 'midleft'), ("JUGADOR", 188, 'midleft'), ("TRATO", 392, 'midleft')])
    visibles = filas[ini:ini + FILAS_PR]
    for (quien, _t, (situacion, nombre, detalle)), (fila, b) in zip(visibles, rects_prestamos(len(visibles))):
        M.fila(screen, fila, encima=fila.collidepoint(mouse_pos))
        llega = situacion == "A PRÉSTAMO"
        r = pygame.Rect(34, fila.centery - 13, 144, 26)
        pygame.draw.rect(screen, M.TINTA if llega else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, M.BORDE_FINO)
        M.texto(screen, situacion, r.center, 15, 'negrita', M.PAPEL if llega else M.TINTA, 'center', r.width - 8)
        M.texto(screen, nombre, (188, fila.centery), 19, 'negrita', ancla='midleft', ancho=196)
        renglones = M.lineas(detalle, b.x - 402, 16, maximo=2)
        for n, ln in enumerate(renglones):
            M.texto(screen, ln, (392, fila.centery + n * 20 - (len(renglones) - 1) * 10), 16, ancla='midleft', ancho=b.x - 402)
        M.boton(screen, b, "CANCELAR" if isinstance(quien, dict) else "CONCLUIR", b.collidepoint(mouse_pos), px=16)
    if len(filas) > FILAS_PR:
        M.deslizador(screen, (R_LISTA.right - 10, FILA_Y0, 6, FILAS_PR * FILA_CONTRATO_H), ini, FILAS_PR, len(filas),
                     R_LISTA, lambda n: estado.__setitem__('prestamos_scroll', n))
    if filas:
        M.texto(screen, f"{ini + 1} a {ini + len(visibles)} de {len(filas)}. CONCLUIR lo devuelve ya, o al abrir el mercado.",
                (R_LISTA.x + 12, R_LISTA.bottom - 12), 15, color=M.GRIS, ancla='midleft')

    M.vineta(screen, R_FICHA, M.TONO)
    x = R_FICHA.x + 16
    M.texto(screen, "En la vitrina", (x, R_FICHA.y + 28), 32, 'titulo', ancla='midleft')
    for k, ln in enumerate(M.lineas("Los tuyos que ofreces a préstamo. Si a un club le gusta uno, te llega la oferta.", R_FICHA.width - 32, 17, maximo=2)):
        M.texto(screen, ln, (x, R_FICHA.y + 52 + k * 21), 17, color=M.GRIS)
    vitrina = _vitrina(estado)
    if not vitrina:
        M.texto(screen, "Vacía.", (x, R_FICHA.y + 144), 19, 'negrita', ancla='midleft')
        M.texto(screen, "Nadie quiere irse, o nadie se ha enterado.", (x, R_FICHA.y + 170), 17, ancla='midleft', ancho=R_FICHA.width - 32)
    for i, j in enumerate(vitrina[:FILAS_VITRINA]):
        b = rect_vitrina(i)
        fila = pygame.Rect(R_FICHA.x + 14, b.y - 6, R_FICHA.width - 28, 44)
        pygame.draw.rect(screen, M.PAPEL, fila)
        pygame.draw.rect(screen, M.TINTA, fila, M.BORDE_FINO)
        FJ.chip_puesto(screen, (fila.x + 8, fila.centery - 12, 46, 24), PS.puesto_de(j))
        M.texto(screen, j.nombre_completo, (fila.x + 62, fila.centery), 18, 'negrita', ancla='midleft', ancho=b.x - fila.x - 104)
        M.texto(screen, j.overall, (b.x - 10, fila.centery + 1), 24, 'titulo', ancla='midright')
        M.boton(screen, b, "QUITAR", b.collidepoint(mouse_pos), px=15, registrar=False)
        navegacion.registrar(b, f"QUITAR {j.apellido}")
    if len(vitrina) > FILAS_VITRINA:
        M.texto(screen, f"y {len(vitrina) - FILAS_VITRINA} más: se quitan con P en Jugadores.", (x, R_FICHA.bottom - 122), 16, ancla='midleft')
    r = rect_ceder()
    M.boton(screen, r, "ELEGIR A OTRO", r.collidepoint(mouse_pos), principal=True)


def rect_ceder() -> pygame.Rect:
    """Lleva a Jugadores para poner a alguien en la lista de préstamo."""
    return pygame.Rect(R_FICHA.x + 14, R_FICHA.bottom - 60, R_FICHA.width - 28, 46)


def _scroll_prestamos(estado: dict, n: int) -> int:
    s = max(0, min(max(0, n - FILAS_PR), int(estado.get('prestamos_scroll', 0) or 0)))
    estado['prestamos_scroll'] = s
    return s


def _dibujar_overlay_liberar(screen, estado: dict, jugadores: list, mouse_pos) -> None:
    """v0.4.27.0: ventana modal: a quién se libera, cuánto cuesta y cómo queda el saldo; CONFIRMAR / CANCELAR."""
    jid = estado.get('plantilla_liberar_sel')
    j = next((q for q in jugadores if getattr(q, 'id', None) == jid), None)
    if j is None:
        estado.pop('plantilla_liberar_sel', None)
        return
    from alpha_football.negociacion import INDEMNIZACION_LIBERACION, dinero_exacto, indemnizacion_liberacion
    costo = indemnizacion_liberacion(j)
    saldo = int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0)
    anios = _num(getattr(j, 'contrato_anios', 0))
    libre = M.ventana(screen, R_OVERLAY_LIB, "¿Liberar al jugador?")
    x, derecha, y = libre.x, libre.right, libre.y + 12
    M.texto(screen, j.nombre_completo, (x, y), 30, 'titulo', ancla='midleft', ancho=330, minimo=20)
    M.texto(screen, f"{PS.puesto_de(j)}, {j.edad} años, media {j.overall}", (derecha, y), 18, 'negrita', ancla='midright')
    y += 40
    for nombre, v, malo in (("Contrato", f"{anios} año{'s' if anios != 1 else ''} a {dinero_exacto(getattr(j, 'salario', 0))}", False),
                            ("Indemnización que pagas", dinero_exacto(costo), True),
                            ("Saldo del club", f"{dinero_exacto(saldo)} → {dinero_exacto(saldo - costo)}", saldo < costo)):
        M.texto(screen, nombre, (x, y), 18, ancla='midleft')
        M.texto(screen, v, (derecha, y), 19, 'negrita', M.ROJO if malo else M.TINTA, 'midright', 400)
        y += 32
    for t in (f"Es el {round(INDEMNIZACION_LIBERACION * 100)} % del sueldo por cada año que le queda.",
              "Sale de tu plantilla y queda como agente libre."):
        M.texto(screen, t, (x, y), 17, color=M.GRIS, ancla='midleft', ancho=libre.width)
        y += 24
    rs = rects_overlay_liberar()
    M.boton(screen, rs['confirmar'], "CONFIRMAR (Enter)", rs['confirmar'].collidepoint(mouse_pos), principal=True)
    M.boton(screen, rs['cancelar'], "CANCELAR (Esc)", rs['cancelar'].collidepoint(mouse_pos))


# ---- la ventana del dorsal
R_DORSAL = pygame.Rect(130, 74, 1020, 560)


def rect_numero(n: int) -> pygame.Rect:
    return pygame.Rect(R_DORSAL.x + 300 + (n - 1) % 11 * 64, R_DORSAL.y + 68 + (n - 1) // 11 * 46, 58, 40)


def rect_cerrar_dorsal() -> pygame.Rect:
    return pygame.Rect(R_DORSAL.x + 40, R_DORSAL.bottom - 66, 210, 44)


def abrir_dorsal(estado: dict, j) -> None:
    from alpha_football.identidad import dorsales
    dorsales(estado['mi_equipo'])
    estado['plantilla_dorsal'], estado['plantilla_dorsal_tecleado'] = j.id, ''
    navegacion.enfocar(rect_numero(j.dorsal))


def _del_dorsal(estado: dict, equipo):
    return next((q for q in equipo.jugadores if q.id == estado.get('plantilla_dorsal')), None)


def _atender_dorsal(estado: dict, equipo, teclas: list, click) -> None:
    j = _del_dorsal(estado, equipo)
    if j is None or pygame.K_ESCAPE in teclas or (click and (rect_cerrar_dorsal().collidepoint(click) or not R_DORSAL.collidepoint(click))):
        estado.pop('plantilla_dorsal', None)
        return
    for k in teclas:                                         # teclear el número lleva el foco hasta él; Enter lo pone
        d = k - pygame.K_0 if pygame.K_0 <= k <= pygame.K_9 else k - pygame.K_KP_1 + 1 if pygame.K_KP_1 <= k <= pygame.K_KP_9 else 0 if k == pygame.K_KP_0 else None
        if d is None:
            continue
        t = estado.get('plantilla_dorsal_tecleado', '') + str(d)
        t = (t if len(t) <= 2 else str(d)).lstrip('0')
        estado['plantilla_dorsal_tecleado'] = t
        if t:
            estado['nav_raton'] = False                      # manda el teclado: Enter toma el número enfocado
            navegacion.enfocar(rect_numero(int(t)))
    n = next((n for n in range(1, 100) if click and rect_numero(n).collidepoint(click)), None)
    if n is None:
        return
    from alpha_football.identidad import poner_dorsal
    antes = j.dorsal
    otro = poner_dorsal(equipo, j, n)
    estado.pop('plantilla_dorsal', None)
    if n != antes:
        _avisar(estado, f"{j.nombre_corto} se queda con el {n} y {otro.nombre_corto} pasa al {antes}" if otro else f"{j.nombre_corto} ahora lleva el {n}")


def _dibujar_dorsal(screen, estado: dict, equipo, mouse_pos) -> None:
    """Los 99 números: en gris, los que ya tienen dueño; el enfocado se prueba en la camiseta."""
    from alpha_football.ui import camiseta
    j = _del_dorsal(estado, equipo)
    if j is None:
        return
    foco = navegacion.enfocado()
    M.ventana(screen, R_DORSAL, f"El dorsal de {j.nombre_corto}")
    duenos = {q.dorsal: q for q in equipo.jugadores}
    # el del ratón manda; si no, el del foco
    n = next((n for n in range(1, 100) if rect_numero(n).collidepoint(mouse_pos)), None) if estado.get('nav_raton', True) else None
    n = n or next((n for n in range(1, 100) if foco and foco['rect'] == rect_numero(n)), j.dorsal)
    for i in range(1, 100):
        r, dueno = rect_numero(i), duenos.get(i)
        suyo, encima = dueno is j, i == n
        navegacion.registrar(r, str(i), principal=suyo)
        pygame.draw.rect(screen, M.ROJO if suyo else M.TINTA if encima else M.TONO if dueno else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2)
        M.texto(screen, i, (r.centerx, r.centery + 1), 26, 'titulo', M.PAPEL if suyo or encima else M.GRIS if dueno else M.TINTA, 'center')
    x = R_DORSAL.x + 145
    camiseta.dibujar(screen, equipo, (x, R_DORSAL.y + 210), 'grande', n)
    dueno = duenos.get(n)
    t = "Es el que lleva hoy" if dueno is j else f"Es de {dueno.nombre_corto}" if dueno else "Está libre"
    M.texto(screen, t, (x, R_DORSAL.y + 392), 20, 'negrita', ancla='center', ancho=262, minimo=14)
    if dueno and dueno is not j:
        M.texto(screen, f"Si lo eliges, él pasa al {j.dorsal}.", (x, R_DORSAL.y + 420), 17, color=M.GRIS, ancla='center', ancho=262, minimo=14)
    M.boton(screen, rect_cerrar_dorsal(), "CANCELAR (Esc)", rect_cerrar_dorsal().collidepoint(mouse_pos), px=18)


def _dibujar_aviso(screen, estado: dict) -> None:
    ahora = pygame.time.get_ticks()
    msg, lib = estado.get('plantilla_msg'), estado.get('plantilla_liberar_msg')
    if lib and ahora < lib[2]:
        M.aviso(screen, lib[0], (640, 660), lib[1] == 'rojo')
    elif msg and ahora < msg[1]:
        M.aviso(screen, msg[0], (640, 660), len(msg) > 2 and msg[2])


# ════════════════════════════════════════════════════════════ la pantalla

def _a_la_vista(scroll: int, pos: int, visibles: int) -> int:
    return pos if pos < scroll else max(scroll, pos - visibles + 1)


def _cambiar_tab(estado: dict, tab: str) -> None:
    estado['plantilla_tab'] = tab
    estado['plantilla_centrar'] = True
    estado.pop('entreno_curso', None)
    estado.pop('entreno_quitar', None)


def _clic_prestamos(estado: dict, click) -> None:
    filas = _filas_prestamos(estado)
    ini = _scroll_prestamos(estado, len(filas))
    visibles = filas[ini:ini + FILAS_PR]
    for (quien, *_r), (_fila, b) in zip(visibles, rects_prestamos(len(visibles))):
        if b.collidepoint(click):
            from alpha_football.prestamos import cancelar_pendiente, terminar
            _avisar(estado, cancelar_pendiente(estado, quien) if isinstance(quien, dict) else terminar(estado, quien))
            return
    for i, j in enumerate(_vitrina(estado)[:FILAS_VITRINA]):
        if rect_vitrina(i).collidepoint(click):
            from alpha_football.prestamos import alternar_lista
            alternar_lista(estado, j)
            return
    if rect_ceder().collidepoint(click):
        _cambiar_tab(estado, 'jugadores')
        _avisar(estado, "Elige a uno y pulsa PRÉSTAMO (P).")


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Pantalla de plantilla. Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        mi_equipo = estado.get('mi_equipo')
        if mi_equipo is None or not getattr(mi_equipo, 'jugadores', None):
            return 'league_screen'
        from alpha_football.finanzas import asegurar_contrato
        from alpha_football.identidad import dorsales
        tab = estado.get('plantilla_tab')
        if tab not in dict(PESTANAS):
            tab = estado['plantilla_tab'] = 'jugadores'

        mouse_pos = pygame.mouse.get_pos()
        click, teclas, rueda = None, [], 0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    click = ev.pos
                elif ev.button in (4, 5):
                    rueda += -1 if ev.button == 4 else 1
            elif ev.type == pygame.KEYDOWN:
                teclas.append(ev.key)

        destino = _atender(estado, mi_equipo, tab, teclas, click, rueda)
        if destino:
            return destino

        # --- Dibujo ---
        jugadores = list(mi_equipo.jugadores)
        for j in jugadores:
            if not j.salario and not j.contrato_anios:        # el contrato inicial se fija la primera vez que se mira
                asegurar_contrato(j)
        if any(j.dorsal_club != mi_equipo.nombre or not j.dorsal for j in jugadores):
            dorsales(mi_equipo)
        tab = estado['plantilla_tab']
        draw_gradient_bg(screen)
        _dibujar_cabecera(screen, estado, jugadores, tab, mouse_pos)
        orden, sel, scroll = _seleccion(estado, jugadores, tab)
        if tab == 'jugadores':
            _dibujar_jugadores(screen, estado, jugadores, orden, sel, scroll, mouse_pos)
        elif tab == 'contratos':
            _dibujar_contratos(screen, estado, jugadores, orden, sel, scroll, mouse_pos)
        elif tab == 'prestamos':
            _dibujar_prestamos(screen, estado, mouse_pos)
        else:
            ENT.dibujar(screen, estado, mouse_pos)
        if estado.get('plantilla_ficha'):
            j = jugadores[sel]
            FJ.dibujar_ventana(screen, j, acciones_ficha(estado, j), mouse_pos, _estado_txt(estado, j, sel in _titulares(estado)),
                               _extras(j), mi_equipo)
        if estado.get('plantilla_liberar_sel') is not None:
            _dibujar_overlay_liberar(screen, estado, jugadores, mouse_pos)
        if estado.get('plantilla_dorsal') is not None:
            _dibujar_dorsal(screen, estado, mi_equipo, mouse_pos)
        CV.dibujar(screen, estado, mouse_pos)
        _dibujar_aviso(screen, estado)
        return None
    except Exception as e:
        logger.error(f"Error en plantilla_screen: {e}", exc_info=True)
        return 'league_screen'


def _seleccion(estado: dict, jugadores: list, tab: str) -> tuple:
    """(orden de la lista, índice elegido, scroll) de la pestaña; deja todo dentro de sus límites."""
    centrar = estado.pop('plantilla_centrar', None)
    sel = estado.get('plantilla_sel')
    if not (isinstance(sel, int) and 0 <= sel < len(jugadores)):
        sel = None
    if tab == 'contratos':
        orden, clave, visibles = orden_contratos(jugadores), 'contratos_scroll', FILAS_CONTRATOS
    else:
        estado['plantilla_orden'] = normalizar_orden(estado.get('plantilla_orden'))     # v3.6.0: (clave, desc)
        todos = ordenar_plantilla(jugadores, *estado['plantilla_orden'])
        orden, clave, visibles = _filtrar(todos, jugadores, estado.get('plantilla_filtro') or ''), 'plantilla_scroll', FILAS_VISIBLES
        if centrar and sel is not None and sel not in orden:      # viene de un mensaje: su jugador se ve sí o sí
            estado['plantilla_filtro'] = ''
            orden = todos
    if sel not in orden:
        sel = orden[0] if orden else sel or 0
    scroll = int(estado.get(clave, 0) or 0)
    if centrar and sel in orden:
        scroll = _a_la_vista(scroll, orden.index(sel), visibles)
    scroll = max(0, min(len(orden) - visibles, scroll))
    estado[clave], estado['plantilla_sel'] = scroll, sel
    return orden, sel, scroll


def _atender(estado: dict, mi_equipo, tab: str, teclas: list, click, rueda: int) -> Optional[str]:
    """Lo que hacen las teclas y los clics de este cuadro."""
    jugadores = list(mi_equipo.jugadores)
    if estado.get('plantilla_liberar_sel') is not None:       # v0.4.27.0: la confirmación de liberar es modal
        rs = rects_overlay_liberar()
        if (click and rs['confirmar'].collidepoint(click)) or pygame.K_RETURN in teclas or pygame.K_KP_ENTER in teclas:
            _confirmar_liberar(estado, jugadores)
        elif (click and (rs['cancelar'].collidepoint(click) or not R_OVERLAY_LIB.collidepoint(click))) \
                or any(k in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_n) for k in teclas):
            estado.pop('plantilla_liberar_sel', None)
        return None
    if estado.get('plantilla_dorsal') is not None:            # la ventana de los números, también
        _atender_dorsal(estado, mi_equipo, teclas, click)
        return None
    if estado.get('capitan_ventana') is not None:             # y la de la cinta
        texto = CV.manejar(estado, teclas, click)
        if texto:
            _avisar(estado, texto)
        return None
    orden, sel, scroll = _seleccion(estado, jugadores, tab)
    if estado.get('plantilla_ficha'):
        clave = FJ.accion_ventana(acciones_ficha(estado, jugadores[sel]), teclas, click)
        return _accion(estado, clave, jugadores, sel) if clave else None

    finanzas = _de_finanzas(estado, tab)
    if finanzas:
        otra = None
        if pygame.K_TAB in teclas:
            paso = -1 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 1
            claves = [c for c, _t in FC.PESTANAS]
            otra = claves[(claves.index('contratos') + paso) % len(claves)]
        elif click:
            otra = next((c for c, r in FC.rects_pestanas().items() if r.collidepoint(click)), None)
            if otra is None and _rects()['volver'].collidepoint(click):
                estado.pop('contratos_finanzas', None)
                return 'league_screen'
        if otra == 'contratos':
            return None
        if otra:
            estado.pop('contratos_finanzas', None)
            return FC.abrir(estado, otra)
    elif not ENT.ventana_abierta(estado):
        if pygame.K_TAB in teclas:
            claves = [c for c, _t in PESTANAS]
            _cambiar_tab(estado, claves[(claves.index(tab) + 1) % len(claves)])
            return None
        if click:
            if _rects()['volver'].collidepoint(click):
                return 'league_screen'
            otra = next((c for c, r in rects_pestanas().items() if r.collidepoint(click)), None)
            if otra:
                _cambiar_tab(estado, otra)
                return None
    if tab == 'entrenamiento':
        return 'league_screen' if ENT.manejar(estado, teclas, click, rueda) == 'salir' else None
    if pygame.K_ESCAPE in teclas or pygame.K_BACKSPACE in teclas:
        estado.pop('contratos_finanzas', None)
        return 'league_screen'
    if orden and tab in ('jugadores', 'contratos') and (pygame.K_x in teclas or (click and R_COMPARAR.collidepoint(click))):
        comparar.abrir(estado, jugadores[sel])
        return None
    if tab == 'prestamos':
        estado['prestamos_scroll'] = (int(estado.get('prestamos_scroll', 0) or 0) + rueda
                                      + teclas.count(pygame.K_DOWN) - teclas.count(pygame.K_UP))
        if click:
            _clic_prestamos(estado, click)
        return None
    if not orden and tab == 'contratos':
        return None

    # Jugadores y Contratos: la misma selección, cada una con su lista y sus botones
    contratos = tab == 'contratos'
    visibles, clave_scroll = (FILAS_CONTRATOS, 'contratos_scroll') if contratos else (FILAS_VISIBLES, 'plantilla_scroll')
    scroll += rueda
    atajos = {pygame.K_t: 'transferible', pygame.K_l: 'liberar', pygame.K_r: 'renovar', pygame.K_p: 'lista_prestamo',
              pygame.K_c: 'curso', pygame.K_n: 'dorsal', pygame.K_b: 'capitan', pygame.K_v: 'ficha', pygame.K_RETURN: 'ficha', pygame.K_KP_ENTER: 'ficha'}
    for k in teclas:
        if orden and k in (pygame.K_UP, pygame.K_DOWN):
            pos = max(0, min(len(orden) - 1, orden.index(sel) + (1 if k == pygame.K_DOWN else -1)))
            sel = orden[pos]
            scroll = _a_la_vista(scroll, pos, visibles)
        elif orden and k in atajos:
            estado['plantilla_sel'], estado[clave_scroll] = sel, scroll
            return _accion(estado, atajos[k], jugadores, sel)
        elif not contratos and k == pygame.K_s:
            estado['plantilla_orden'] = _siguiente_orden(estado['plantilla_orden'])
        elif not contratos and k == pygame.K_f:
            lineas = [c for c, _t in FILTROS]
            estado['plantilla_filtro'] = lineas[(lineas.index(estado.get('plantilla_filtro') or '') + 1) % len(lineas)]
            scroll = 0
    estado['plantilla_sel'], estado[clave_scroll] = sel, scroll
    if not click:
        return None
    if not contratos:
        actual = estado['plantilla_orden']
        col = next((c for c, _t, _x in COLUMNAS if rect_columna(c).collidepoint(click)), None)
        if col:                                                     # v3.6.0: clic en encabezado
            estado['plantilla_orden'] = (col, not actual[1]) if col == actual[0] else (col, False)
            return None
        if _rects()['orden'].collidepoint(click):
            estado['plantilla_orden'] = _siguiente_orden(actual)
            return None
        linea = next((c for c, r in rects_filtros().items() if r.collidepoint(click)), None)
        if linea is not None:
            estado['plantilla_filtro'], estado['plantilla_scroll'] = linea, 0
            return None
    if not orden:
        return None
    botones = _rects_contratos() if contratos else {k: r for k, r in _rects().items() if k not in ('orden', 'volver', 'prestamos')}
    clave = next((c for c, r in botones.items() if r.collidepoint(click)), None)
    if clave:
        return _accion(estado, clave, jugadores, sel)
    for i in range(min(visibles, len(orden) - scroll)):
        if (rect_fila_contrato(i) if contratos else _rect_fila(i)).collidepoint(click):
            if not contratos and click[0] < COLUMNAS[1][2] - 6:       # el número se cambia tocándolo
                estado['plantilla_sel'] = orden[scroll + i]
                return _accion(estado, 'dorsal', jugadores, orden[scroll + i])
            if orden[scroll + i] == sel:
                return _accion(estado, 'ficha', jugadores, sel)
            estado['plantilla_sel'] = orden[scroll + i]
            break
    return None
