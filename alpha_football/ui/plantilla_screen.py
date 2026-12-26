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

from alpha_football.ui import direccion_comun as DC, finanzas_comun as FC
from alpha_football.ui import mercado_comun as MC
from alpha_football import forma as FO, posiciones as PS, sanciones as S
from alpha_football.cantera_vida import pot_orden, pot_texto
from alpha_football.energia import texto_lesion
from alpha_football import capitan as K
from alpha_football.ui import capitan_ventana as CV, comparar, entrenamiento_screen as ENT, explicaciones as EXP, ficha_jugador as FJ
from alpha_football.ui import flecha_forma as FF, manga as M, mundo, navegacion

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
R_RETRATO_JUGADOR = pygame.Rect(R_FICHA.x, R_FICHA.y, 178, 184)
R_COMPARAR = pygame.Rect(942, 11, 162, 32)          # Jugadores y Contratos: el elegido contra otro
EXPLICA_COLUMNA = {'pos': 'puesto', 'media': 'media', 'pot': 'potencial', 'forma': 'forma', 'energia': 'energia',
                   'moral': 'moral'}
FILA_Y0 = 140
FILAS_VISIBLES = 8                                   # v0.4.18.0: 8 por página
FILA_H = 66
# (clave de orden, título, x). Clic en el encabezado ordena; otro clic invierte.
COLUMNAS = [('dorsal', "N.º", 24), ('pos', "PUESTO", 54), ('nombre', "JUGADOR", 120), ('edad', "EDAD", 368),
            ('media', "MEDIA", 414), ('pot', "TECHO", 464), ('forma', "FORMA", 514), ('energia', "ENERGÍA", 574),
            ('moral', "MORAL", 640), ('contrato', "AÑOS", 706), ('valor', "VALOR", 752)]
R_VACIO_FILTRO = pygame.Rect(R_LISTA.centerx - 120, R_LISTA.y + 390, 240, 44)
R_PREST_BUSCAR = pygame.Rect(R_LISTA.x + 34, R_LISTA.y + 440, 240, 44)
R_PREST_CEDER = pygame.Rect(R_LISTA.x + 422, R_LISTA.y + 440, 240, 44)

FILAS_CONTRATOS = 8
FILA_CONTRATO_Y0 = 180
FILA_CONTRATO_H = 60
R_RETRATO_CONTRATO = pygame.Rect(R_FICHA.x + 14, R_FICHA.y + 110, 100, 114)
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
        'volver': pygame.Rect(1114, 11, 134, 32),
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
    return pygame.Rect(R_LISTA.x + 4, FILA_CONTRATO_Y0 + i * FILA_CONTRATO_H, R_LISTA.width - 18, FILA_CONTRATO_H - 4)


def rect_renovar_fila(i: int) -> pygame.Rect:
    """Botón rápido de renovación en un toque dentro de la fila i de Contratos."""
    fila = rect_fila_contrato(i)
    return pygame.Rect(fila.right - 92, fila.centery - 15, 84, 30)


def rects_prestamos(n: int) -> list:
    """[(fila, botón CONCLUIR)] de cada préstamo visible."""
    out = []
    for i in range(min(n, FILAS_PR)):
        fila = pygame.Rect(R_LISTA.x + 3, FILA_Y0 + i * 53, R_LISTA.width - 14, 53)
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
    finanzas = _de_finanzas(estado, tab)
    if finanzas:
        vencen = sum(_num(getattr(q, 'contrato_anios', 0)) <= 1 and not getattr(q, 'prestamo', None) for q in jugadores)
        detalle = (f"{estado['mi_equipo'].nombre}  ·  {len(jugadores)} jugadores"
                   + (f"  ·  {vencen} por vencer" if vencen else "  ·  todos con contrato"))
        FC.cabecera(screen, estado, 'contratos', mouse_pos, "Contratos", _rects()['volver'],
                    detalle, extra_btn=(R_COMPARAR, "COMPARAR (X)"),
                    edicion=f"Temporada {estado.get('temporada', 1)}")
        return
    partes = [estado['mi_equipo'].nombre, f"{len(jugadores)} jugadores"]
    for n, uno, varios in ((sum(bool(getattr(j, 'transferible', False)) for j in jugadores), "transferible", "transferibles"),
                           (sum(j.lesion_dias > 0 for j in jugadores), "lesionado", "lesionados"),
                           (sum(S.sancionado_en_algo(j) for j in jugadores), "sancionado", "sancionados")):
        if n:
            partes.append(f"{n} {uno if n == 1 else varios}")
    r = _rects()['volver']
    extras = ((R_COMPARAR, "COMPARAR (X)", 17),) if tab in ('jugadores', 'contratos') else ()
    DC.cabecera(screen, estado, "Plantilla", mouse_pos, " · ".join(partes), r_volver=r, botones_extra=extras)
    try:
        n_pr = len(_filas_prestamos(estado))
    except Exception as e:
        logger.error(f"No se pudieron contar los préstamos: {e}")
        n_pr = 0
    rs = rects_pestanas()
    DC.dibujar_pestanas(screen, [(c, t, rs[c]) for c, t in PESTANAS], tab, mouse_pos,
                        grupo='plantilla', badges={'prestamos': n_pr} if n_pr else None)


def _encabezado(screen, columnas: list) -> None:
    """Títulos de una tabla sin orden: [(título, x, ancla)]."""
    for t, x, ancla in columnas:
        M.texto(screen, t, (x, R_LISTA.y + 20), 14, 'negrita', DC.VERDE_TINTA, ancla, minimo=DC.minimo(14))
    pygame.draw.line(screen, M.TINTA, (R_LISTA.x + 3, FILA_Y0 - 2), (R_LISTA.right - 4, FILA_Y0 - 2), 2)


def _barrita(screen, x: int, y: int, valor: int, ancho: int, color, alerta: bool, sobre_tinta: bool,
             color_ok: Optional[tuple] = None) -> None:
    """Número legible y su barra de nivel dibujada debajo (energía y moral)."""
    c_txt = (M.ROJO_CLARO if sobre_tinta else M.ROJO) if alerta else color
    M.texto(screen, valor, (x, y - 10), 16, 'negrita', c_txt, 'midleft', ancho, DC.minimo(14))
    c_lleno = c_txt if alerta else (color_ok or color)
    c_fondo = (58, 72, 64) if sobre_tinta else DC.HOJA_SUAVE
    DC.barra_metrica(screen, x, y + 4, ancho, 8, valor, 100, c_lleno, c_fondo)
    if not sobre_tinta:
        pygame.draw.rect(screen, DC.LINEA_SUAVE, (x, y + 4, ancho, 8), 1)


def _dibujar_etiquetas(screen, estados: list, x: int, y: int, ancho: int, sobre_tinta: bool) -> None:
    """Los estados en etiquetas, las que quepan; si sobran, «+1»."""
    fin = x + ancho
    for n, (t, malo) in enumerate(estados):
        w = M.fuente(14, 'negrita').size(t)[0] + 12
        resto = len(estados) - n
        limite = fin - (28 if resto > 1 else 0)
        if x + w > limite:
            if n == 0:
                w = max(44, limite - x)
            else:
                M.texto(screen, f"+{resto}", (x, y), 14, 'negrita', M.PAPEL if sobre_tinta else M.TINTA, 'midleft', minimo=DC.minimo(14))
                return
        r = pygame.Rect(x, y - 10, w, 20)
        pygame.draw.rect(screen, M.ROJO if malo else (DC.VERDE_MED if sobre_tinta else DC.HOJA_SUAVE), r)
        pygame.draw.rect(screen, M.ROJO if malo else (DC.ACENTO if sobre_tinta else M.TINTA), r, 1)
        M.texto(screen, t, r.center, 14, 'negrita', M.PAPEL if (malo or sobre_tinta) else M.TINTA, 'center', w - 6, DC.minimo(14))
        x = r.right + 5


def _dibujar_lista(screen, estado, jugadores: list, orden: list, sel: int, scroll: int, mouse_pos) -> None:
    from alpha_football.energia import UMBRAL_AMARILLO, UMBRAL_ROJO
    from alpha_football.vestuario import UMBRAL_MORAL_SALIR
    mi = estado['mi_equipo']
    DC.hoja(screen, R_LISTA, M.PAPEL, banda_top=M.TINTA)
    # Cabecera de columnas: solo destaca y enseña su explicación al pasar el ratón encima
    pygame.draw.rect(screen, DC.HOJA_SUAVE, (R_LISTA.x, R_LISTA.y + 4, R_LISTA.width, FILA_Y0 - R_LISTA.y - 6))
    clave_o, desc = normalizar_orden(estado['plantilla_orden'])
    for clave, titulo, x in COLUMNAS:
        r = rect_columna(clave)
        navegacion.registrar(r, titulo)
        EXP.registrar(r, EXPLICA_COLUMNA.get(clave))
        activo = clave == clave_o
        encima_col = r.collidepoint(mouse_pos)
        if encima_col:
            pygame.draw.rect(screen, DC.ACENTO, r)
        d = M.texto(screen, titulo, (x, r.centery), 14, 'negrita',
                    M.TINTA if (activo or encima_col) else DC.VERDE_TINTA, 'midleft',
                    r.width - (14 if activo else 4), DC.minimo(14))
        if activo:
            M.signo(screen, '▼' if desc else '▲', pygame.Rect(d.right + 2, r.centery - 5, 9, 9), M.TINTA)
    pygame.draw.line(screen, M.TINTA, (R_LISTA.x, FILA_Y0 - 2), (R_LISTA.right - 1, FILA_Y0 - 2), 2)
    if not orden:
        # Escena vacía con cancha y acción útil para limpiar el filtro
        cancha_v = pygame.Rect(R_LISTA.x + 110, R_LISTA.y + 66, R_LISTA.width - 220, 210)
        DC.cancha_verde(screen, cancha_v)
        linea_txt = dict(FILTROS).get(estado.get('plantilla_filtro') or '', "esa línea")
        M.texto(screen, f"Sin jugadores en {linea_txt}", (R_LISTA.centerx, cancha_v.bottom + 36), 34, 'titulo', M.TINTA, 'center', R_LISTA.width - 48)
        M.texto(screen, "Esa línea está de vacaciones: quita el filtro o sal al mercado.",
                (R_LISTA.centerx, cancha_v.bottom + 72), 18, 'texto', DC.VERDE_TINTA, 'center', R_LISTA.width - 60, DC.minimo(14))
        M.boton(screen, R_VACIO_FILTRO, "VER TODA LA PLANTILLA (F)", R_VACIO_FILTRO.collidepoint(mouse_pos), principal=True, px=18)
        return
    titulares = _titulares(estado)
    try:   # v0.4.11.0: goles de liga + copa, con el índice calculado una vez por cuadro
        from alpha_football import competiciones as CP
        indice, club = CP.goles_copa(estado), mi.nombre

        def goles(jug):
            return CP.goles_totales(estado, jug, club, indice)
    except Exception:
        def goles(jug):
            return jug.goles
    xs = {c: x for c, _t, x in COLUMNAS}
    cap = K.de(mi)
    pulso_sel = DC.pulso(estado)
    for i in range(min(FILAS_VISIBLES, len(orden) - scroll)):
        k = scroll + i
        idx = orden[k]
        j, r = jugadores[idx], _rect_fila(i)
        navegacion.fila(r, 'plantilla', k, orden.index(sel), len(orden), enter=True)
        tinta = idx == sel
        encima = r.collidepoint(mouse_pos)
        fondo_f = M.TINTA if tinta else (DC.HOJA_SUAVE if encima else (M.PAPEL if i % 2 == 0 else (246, 250, 247)))
        pygame.draw.rect(screen, fondo_f, r)
        pygame.draw.line(screen, DC.LINEA_SUAVE if not tinta else DC.VERDE_MED, (r.x, r.bottom - 1), (r.right, r.bottom - 1), 1)
        if tinta:
            grosor = 6 + round(pulso_sel * 2)
            pygame.draw.rect(screen, DC.ACENTO, (r.x, r.y, grosor, r.height))
        elif idx in titulares:
            pygame.draw.rect(screen, DC.CESPED, (r.x, r.y, 4, r.height))
        color = M.PAPEL if tinta else M.TINTA
        segundo = DC.TIZA if tinta else DC.VERDE_TINTA
        yc = r.centery

        # Dorsal clicable para cambiar número
        M.texto(screen, j.dorsal or '', (xs['dorsal'] + 18, yc + 1), 22, 'titulo', DC.ACENTO if tinta else M.TINTA, 'center', 21, 14)
        # Puesto
        FJ.chip_puesto(screen, (xs['pos'], yc - 13, 48, 26), PS.puesto_de(j))
        # Cara del jugador (clic en la cara abre la ficha completa)
        r_cara = pygame.Rect(xs['nombre'], r.y + 6, 44, r.height - 12)
        MC.cara(screen, r_cara, estado, j, mi, zoom=1.22)
        pygame.draw.rect(screen, DC.ACENTO if tinta else M.TINTA, r_cara, 1)

        # Nombre + capitán + estados / estadísticas
        x_nom = r_cara.right + 8
        w_nom = xs['edad'] - x_nom - 6
        estados = estados_de(estado, j)
        d = MC.nombre(screen, j.nombre_corto, (x_nom, yc - 13), 19, 'negrita' if idx in titulares else 'texto', color,
                      'midleft', w_nom - (24 if j is cap else 0), DC.minimo(14))
        if j is cap:
            EXP.registrar(M.letra_c(screen, (d.right + 13, yc - 13)), 'capitan')
        if estados:
            _dibujar_etiquetas(screen, estados, x_nom, yc + 14, w_nom, tinta)
        else:
            nota = float(getattr(j, 'promedio_nota', 0.0) or 0.0)
            if j.partidos_jugados:
                t = f"{j.partidos_jugados} PJ · {goles(j)} G · {getattr(j, 'asistencias', 0)} A · {nota:.1f}"
            else:
                t = "Titular · sin partidos" if idx in titulares else "Sin partidos"
            M.texto(screen, t, (x_nom, yc + 14), 14, 'texto', segundo, 'midleft', w_nom, DC.minimo(14))

        # Edad
        M.texto(screen, j.edad, (xs['edad'] + 14, yc), 18, 'negrita' if j.edad <= 21 else 'texto', color, 'center', 34, DC.minimo(14))
        # Media y Techo en cajas manga con jerarquía clara también en la fila elegida
        r_m = pygame.Rect(xs['media'], yc - 16, 44, 32)
        r_p = pygame.Rect(xs['pot'], yc - 16, 44, 32)
        if tinta:
            pygame.draw.rect(screen, DC.ACENTO, r_m)
            M.texto(screen, j.overall, (r_m.centerx, r_m.centery + 1), 24, 'titulo', M.TINTA, 'center', r_m.width - 4, 15)
            pygame.draw.rect(screen, DC.VERDE_OSC, r_p)
            pygame.draw.rect(screen, DC.ACENTO, r_p, 2)
            M.texto(screen, pot_texto(j), (r_p.centerx, r_p.centery + 1), 20, 'titulo', M.PAPEL, 'center', r_p.width - 4, 15)
        else:
            MC.caja_media(screen, r_m, j.overall, llena=True, px=24)
            MC.caja_media(screen, r_p, pot_texto(j), llena=False, px=20)
        # Forma (flecha PES clara, sin texto diminuto)
        FF.poner(screen, j, (xs['forma'] + 22, yc), 24)
        # Energía y Moral con barras dibujadas
        energia, moral = _num(getattr(j, 'energia', 100)), _num(getattr(j, 'moral', 70))
        col_en = DC.ACENTO if tinta else (DC.CESPED if energia >= UMBRAL_AMARILLO else DC.AMBAR)
        col_mo = DC.ACENTO if tinta else (DC.CESPED if moral >= 65 else DC.AMBAR)
        _barrita(screen, xs['energia'], yc, energia, 54, color, energia < UMBRAL_ROJO, tinta, col_en)
        _barrita(screen, xs['moral'], yc, moral, 54, color, moral < UMBRAL_MORAL_SALIR, tinta, col_mo)
        # Años de contrato
        anios = _num(getattr(j, 'contrato_anios', 0))
        if anios <= 1 and not getattr(j, 'prestamo', None):
            pill_a = pygame.Rect(xs['contrato'] + 2, yc - 12, 36, 24)
            pygame.draw.rect(screen, M.ROJO, pill_a)
            M.texto(screen, f"{anios}a", pill_a.center, 15, 'negrita', M.PAPEL, 'center', 32, DC.minimo(14))
        else:
            M.texto(screen, f"{anios}a", (xs['contrato'] + 20, yc), 17, 'negrita' if anios <= 1 else 'texto', color, 'center', 38, DC.minimo(14))
        # Valor de mercado
        M.texto(screen, FJ.dinero_corto(_valor(j)), (r.right - 6, yc), 16, 'negrita', color, 'midright', 70, DC.minimo(14))

    M.deslizador(screen, (R_LISTA.right - 10, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), scroll, FILAS_VISIBLES, len(orden),
                 R_LISTA, lambda n: estado.__setitem__('plantilla_scroll', n))
    M.texto(screen, f"{scroll + 1} a {min(len(orden), scroll + FILAS_VISIBLES)} de {len(orden)}  ·  Franja verde: tu once · Clic en la cara o Enter abre la ficha.",
            (R_LISTA.x + 12, R_LISTA.bottom - 14), 14, 'negrita', DC.VERDE_TINTA, 'midleft', R_LISTA.width - 24, DC.minimo(14))


def _extras(j) -> list:
    out = [(f"Amarillas: {S.texto_amarillas(j)}", 'azul'), (f"Liderazgo: {K.liderazgo(j)} de 100 · {K.nombre_rango(j)}", 'azul')]
    p = getattr(j, 'prestamo', None)
    if p:
        out.insert(0, (f"A préstamo de {p['dueno']}, vuelve J{p['vuelve'][1]} T{p['vuelve'][0]}", 'dorado'))
    return out


def _estado_txt(estado: dict, j, titular: bool) -> str:
    return ", ".join(["Titular" if titular else "Suplente"] + [t.lower() for t, _m in estados_de(estado, j) if not t.startswith("Lesión")])


def _dibujar_ficha(screen, j, titular: bool, mouse_pos, estado: dict) -> None:
    """El elegido manda en grande a la derecha: retrato heroico, media/techo enormes, estado, barras y acciones."""
    from alpha_football.energia import UMBRAL_AMARILLO, UMBRAL_ROJO
    from alpha_football.prestamos import en_lista
    from alpha_football.vestuario import UMBRAL_MORAL_SALIR
    mi = estado['mi_equipo']
    rs = _rects()
    DC.hoja(screen, R_FICHA, M.PAPEL, banda_top=None)

    # ── Banda superior heroica: retrato grande a la izquierda, nombre + media/techo sobre tinta a la derecha ──
    hero = pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.width, 184)
    pygame.draw.rect(screen, M.TINTA, hero)
    dx_cara = round((1.0 - DC.entrada(estado, 'pl_cara', j.id, 180)) * 22)
    MC.cara(screen, R_RETRATO_JUGADOR, estado, j, mi, zoom=1.02, dx=dx_cara)
    # Corte diagonal limpio estilo manga separando el retrato del bloque oscuro
    M.poligono(screen, [(R_RETRATO_JUGADOR.right - 22, hero.y), (R_RETRATO_JUGADOR.right + 8, hero.y),
                        (R_RETRATO_JUGADOR.right - 14, hero.bottom), (R_RETRATO_JUGADOR.right - 44, hero.bottom)], M.TINTA)
    M.poligono(screen, [(R_RETRATO_JUGADOR.right - 26, hero.y), (R_RETRATO_JUGADOR.right - 20, hero.y),
                        (R_RETRATO_JUGADOR.right - 42, hero.bottom), (R_RETRATO_JUGADOR.right - 48, hero.bottom)], DC.ACENTO)
    if R_RETRATO_JUGADOR.collidepoint(mouse_pos):
        pygame.draw.rect(screen, DC.ACENTO, R_RETRATO_JUGADOR, 3)
    # Dorsal sobre el retrato y aviso discreto para abrir ficha
    if j.dorsal:
        badge_n = pygame.Rect(hero.x + 8, hero.y + 8, 40, 32)
        pygame.draw.rect(screen, M.TINTA, badge_n)
        M.texto(screen, j.dorsal, (badge_n.centerx, badge_n.centery + 1), 24, 'titulo', DC.ACENTO, 'center')
    M.etiqueta(screen, "FICHA (V)", (hero.x + 8, hero.bottom - 8), 14, M.TINTA, 'bottomleft')

    # Datos principales sobre tinta
    tx = R_RETRATO_JUGADOR.right - 4
    tw = hero.right - tx - 12
    M.texto(screen, j.nombre, (tx, hero.y + 18), 15, 'negrita', DC.TIZA, 'midleft', tw - 54, DC.minimo(14))
    etq_rol = "TITULAR" if titular else "SUPLENTE"
    M.etiqueta(screen, etq_rol, (hero.right - 10, hero.y + 10), 14, DC.CESPED if titular else DC.VERDE_MED, 'topright')
    MC.nombre(screen, j.apellido or j.nombre, (tx, hero.y + 46), 30, 'titulo', M.PAPEL, 'midleft', tw, 18)

    r_chip = pygame.Rect(tx, hero.y + 66, 48, 24)
    FJ.chip_puesto(screen, r_chip, PS.puesto_de(j))
    EXP.registrar(r_chip, 'puesto')
    M.texto(screen, f"{j.edad} años · {j.nacionalidad or ''}".rstrip(' ·'), (r_chip.right + 8, r_chip.centery),
            14, 'negrita', DC.TIZA, 'midleft', hero.right - r_chip.right - 18, DC.minimo(14))

    # Media y techo enormes
    r_med = M.texto(screen, j.overall, (tx, hero.y + 128), 64, 'titulo', M.PAPEL, 'midleft', 96, 36)
    M.texto(screen, "media", (tx, hero.y + 165), 14, 'negrita', DC.TIZA, 'midleft')
    EXP.registrar((tx, hero.y + 98, 86, 76), 'media')
    x_pot = max(tx + 96, r_med.right + 16)
    M.texto(screen, pot_texto(j), (x_pot, hero.y + 132), 46, 'titulo', DC.ACENTO, 'midleft', hero.right - x_pot - 12, 26)
    M.texto(screen, "techo", (x_pot, hero.y + 165), 14, 'negrita', DC.ACENTO, 'midleft')
    EXP.registrar((x_pot, hero.y + 98, hero.right - x_pot - 10, 76), 'potencial')

    # ── Franja de forma, valor y contrato ──
    banda = pygame.Rect(R_FICHA.x, hero.bottom, R_FICHA.width, 48)
    pygame.draw.rect(screen, DC.HOJA_SUAVE, banda)
    pygame.draw.line(screen, DC.LINEA_SUAVE, (banda.x, banda.bottom - 1), (banda.right, banda.bottom - 1), 1)
    nivel = FO.nivel(j)
    f_rect = FF.poner(screen, j, (banda.x + 24, banda.centery), 24)
    M.texto(screen, FO.TEXTO[nivel].capitalize(), (f_rect.right + 6, banda.centery), 16, 'negrita',
            M.ROJO if nivel in ('pesima', 'mala') else M.TINTA, 'midleft', 96, DC.minimo(14))
    EXP.registrar((banda.x + 8, banda.y + 4, 126, banda.height - 8), 'forma')

    M.texto(screen, FJ.dinero_corto(_valor(j)), (banda.centerx + 18, banda.centery), 22, 'titulo', M.TINTA, 'center', 104, 16)
    anios = _num(getattr(j, 'contrato_anios', 0))
    sueldo_c = FC.dinero(getattr(j, 'salario', 0))
    txt_con = f"{anios}a · {sueldo_c}" if anios or getattr(j, 'salario', 0) else "Sin contrato"
    M.texto(screen, txt_con, (banda.right - 14, banda.centery), 15, 'negrita',
            M.ROJO if (anios <= 1 and not getattr(j, 'prestamo', None)) else DC.VERDE_TINTA, 'midright', 132, DC.minimo(14))

    # ── Atributos (izquierda) y estado físico/mental (derecha) ──
    y0 = banda.bottom + 12
    x_izq, w_col = R_FICHA.x + 14, 182
    x_der = x_izq + w_col + 16
    attrs_izq = (("Ataque", j.ataque), ("Defensa", j.defensa), ("Físico", j.fisico), ("Técnica", j.tecnica), ("Mental", j.mental))
    for i, (etq, val) in enumerate(attrs_izq):
        by = y0 + i * 26
        M.texto(screen, etq, (x_izq, by + 7), 15, 'negrita', M.TINTA, 'midleft', 96, DC.minimo(14))
        M.texto(screen, int(val), (x_izq + w_col, by + 7), 16, 'negrita', M.TINTA, 'midright')
        DC.barra_metrica(screen, x_izq, by + 17, w_col, 6, val, 99, M.TINTA, DC.HOJA_SUAVE)

    energia = _num(getattr(j, 'energia', 100))
    moral = _num(getattr(j, 'moral', 70))
    nota = float(getattr(j, 'promedio_nota', 0.0) or 0.0)
    attrs_der = (
        ("Energía", energia, 100, M.ROJO if energia < UMBRAL_ROJO else (DC.AMBAR if energia < UMBRAL_AMARILLO else DC.CESPED), 'energia'),
        ("Moral", moral, 100, M.ROJO if moral < UMBRAL_MORAL_SALIR else (DC.AMBAR if moral < 65 else DC.CESPED), 'moral'),
        ("Resistencia", _num(getattr(j, 'resistencia', 70)), 99, M.TINTA, None),
        ("Penales", _num(getattr(j, 'penales', 60)), 99, M.TINTA, None),
        ("Nota media", nota, 10.0, DC.VERDE_TINTA if nota >= 7.0 else M.TINTA, None),
    )
    for i, (etq, val, tope_v, col_b, exp_k) in enumerate(attrs_der):
        by = y0 + i * 26
        val_txt = f"{val:.1f}" if exp_k is None and etq == "Nota media" else str(int(val))
        M.texto(screen, etq, (x_der, by + 7), 15, 'negrita', M.TINTA, 'midleft', 110, DC.minimo(14))
        M.texto(screen, val_txt, (x_der + w_col, by + 7), 16, 'negrita', col_b if exp_k else M.TINTA, 'midright')
        DC.barra_metrica(screen, x_der, by + 17, w_col, 6, val, tope_v, col_b, DC.HOJA_SUAVE)
        if exp_k:
            EXP.registrar((x_der, by, w_col, 24), exp_k)

    # ── Resumen de temporada, liderazgo y estados activos ──
    y_res = y0 + 5 * 26 + 8
    pygame.draw.line(screen, DC.LINEA_SUAVE, (x_izq, y_res - 4), (R_FICHA.right - 14, y_res - 4), 1)
    try:
        from alpha_football import competiciones as CP
        goles_j = CP.goles_totales(estado, j, mi.nombre)
    except Exception:
        goles_j = int(getattr(j, 'goles', 0) or 0)
    M.texto(screen, f"{j.partidos_jugados} PJ · {goles_j} G · {getattr(j, 'asistencias', 0)} A  ·  Amarillas {S.texto_amarillas(j)}",
            (x_izq, y_res + 10), 14, 'negrita', M.TINTA, 'midleft', R_FICHA.width - 28, DC.minimo(14))
    lider_txt = f"Liderazgo {K.liderazgo(j)}/100 ({K.nombre_rango(j)})"
    if K.de(mi) is j:
        lider_txt = "Capitán · " + lider_txt
    M.texto(screen, lider_txt, (x_izq, y_res + 31), 14, 'texto', DC.VERDE_TINTA, 'midleft', R_FICHA.width - 28, DC.minimo(14))
    estados = estados_de(estado, j)
    if estados:
        _dibujar_etiquetas(screen, estados, x_izq, y_res + 56, R_FICHA.width - 28, False)
    else:
        M.texto(screen, f"Cláusula: {FC.dinero(getattr(j, 'clausula', 0))}", (x_izq, y_res + 54), 14, 'texto', M.GRIS, 'midleft', R_FICHA.width - 28, DC.minimo(14))

    # ── Botones de acción (mismas coordenadas exactas) ──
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
        DC.hoja(screen, R_FICHA, DC.HOJA_SUAVE, banda_top=DC.ACENTO)
        M.texto(screen, "Sin elegido", (R_FICHA.centerx, R_FICHA.centery - 16), 30, 'titulo', M.TINTA, 'center')
        M.texto(screen, "Cambia el filtro para ver a tus jugadores.", (R_FICHA.centerx, R_FICHA.centery + 18),
                16, 'texto', DC.VERDE_TINTA, 'center', R_FICHA.width - 36, DC.minimo(14))


def _sueldo_pedido(estado: dict, j) -> int:
    """Sueldo anual que pediría `j` para renovar, con respaldo en su valor salarial de mercado."""
    from alpha_football.finanzas import salario_mercado
    try:
        from alpha_football.negociacion import salario_pedido
        return int(salario_pedido(j, 'renovar', 2.0, estado, estado.get('mi_equipo')) or 0)
    except Exception as e:
        logger.debug(f"contratos: usando salario de mercado para {getattr(j, 'nombre_completo', '?')}: {e}")
        return int(salario_mercado(j) or 0)


def _dibujar_contratos(screen, estado, jugadores, orden, sel, scroll, mouse_pos) -> None:
    """Vista de Contratos: quién vence pronto manda, caras en cada fila, sueldo contra lo que pide y renovar con un toque."""
    from alpha_football.finanzas import masa_salarial, salario_mercado
    from alpha_football import directiva as D
    from alpha_football.vestuario import SUELDO_MINIMO_MORAL

    mi = estado['mi_equipo']
    en_finanzas = _de_finanzas(estado, 'contratos')
    if en_finanzas:
        FC.hoja_prensa(screen, R_LISTA, M.PAPEL)
    else:
        M.vineta(screen, R_LISTA)

    # Franja superior de urgencia: quién vence pronto manda + reparto de plazos (como la portada de Finanzas)
    cab = pygame.Rect(R_LISTA.x, R_LISTA.y + (4 if en_finanzas else 0), R_LISTA.width, 48)
    pygame.draw.rect(screen, FC.CREMA if en_finanzas else M.TONO, cab)
    pygame.draw.line(screen, M.TINTA, (cab.x, cab.bottom - 1), (cab.right, cab.bottom - 1), 2)

    propios = [q for q in jugadores if not getattr(q, 'prestamo', None)]
    n1 = sum(_num(getattr(q, 'contrato_anios', 0)) <= 1 for q in propios)
    n2 = sum(_num(getattr(q, 'contrato_anios', 0)) == 2 for q in propios)
    n3 = sum(_num(getattr(q, 'contrato_anios', 0)) >= 3 for q in propios)

    if n1:
        badge = pygame.Rect(cab.x + 12, cab.y + 7, 42, 34)
        pygame.draw.rect(screen, M.ROJO, badge)
        M.texto(screen, n1, (badge.centerx, badge.centery + 1), 30, 'titulo', M.PAPEL, 'center')
        M.texto(screen, "se va gratis al cierre" if n1 == 1 else "se van gratis al cierre",
                (badge.right + 10, cab.centery), 22, 'titulo', M.ROJO, 'midleft', 260, 18)
    else:
        M.texto(screen, "Todos atados esta temporada", (cab.x + 16, cab.centery + 1), 24, 'titulo',
                M.TINTA, 'midleft', 310, 18)

    # Mini barras de reparto por años (eco de la tarjeta de Contratos en la portada)
    tope_g = max(1, n1, n2, n3)
    for gi, (etq, cnt, col_g) in enumerate((("1 año", n1, M.ROJO), ("2 años", n2, M.TINTA), ("3+ años", n3, FC.SEPIA))):
        gx = cab.x + 370 + gi * 144
        M.texto(screen, etq, (gx, cab.y + 13), 14, 'negrita', FC.SEPIA, 'midleft', 62, FC.minimo(14))
        M.texto(screen, cnt, (gx + 130, cab.y + 13), 16, 'negrita', col_g if cnt else FC.SEPIA, 'midright', 36, FC.minimo(14))
        M.barra(screen, (gx, cab.y + 26, 130, 9), cnt, tope_g, col_g, M.PAPEL)

    # Encabezados de la lista
    y_enc = cab.bottom + 12
    for titulo, hx, ancla in (("JUGADOR", R_LISTA.x + 68, 'midleft'), ("MED", R_LISTA.x + 332, 'center'),
                              ("VENCE", R_LISTA.x + 422, 'center'), ("SUELDO → PIDE", R_LISTA.x + 602, 'center'),
                              ("ACCIÓN", R_LISTA.right - 66, 'center')):
        M.texto(screen, titulo, (hx, y_enc), 14, 'negrita', FC.SEPIA if en_finanzas else M.GRIS, ancla)
    pygame.draw.line(screen, FC.LINEA if en_finanzas else M.PISTA,
                     (R_LISTA.x + 4, FILA_CONTRATO_Y0 - 3), (R_LISTA.right - 4, FILA_CONTRATO_Y0 - 3), 1)

    for i in range(min(FILAS_CONTRATOS, len(orden) - scroll)):
        k = scroll + i
        j = jugadores[orden[k]]
        r = rect_fila_contrato(i)
        elegido = orden[k] == sel
        encima = r.collidepoint(mouse_pos)
        navegacion.fila(r, 'contratos', k, orden.index(sel), len(orden), enter=True)

        anios = _num(getattr(j, 'contrato_anios', 0))
        prestado = getattr(j, 'prestamo', None)
        urgente = (anios <= 1 and not prestado)

        fondo_f = M.TINTA if elegido else (FC.CREMA if encima else (M.PAPEL if i % 2 == 0 else (252, 246, 242)))
        pygame.draw.rect(screen, fondo_f, r)
        pygame.draw.rect(screen, M.TINTA if elegido else (FC.LINEA if en_finanzas else M.PISTA), r, 2 if elegido else 1)
        if urgente:
            pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 6, r.height))

        color = M.PAPEL if elegido else M.TINTA
        segundo = M.GRIS_CLARO if elegido else (FC.SEPIA if en_finanzas else M.GRIS)
        rojo = M.ROJO_CLARO if elegido else M.ROJO

        # Cara del jugador (en caché vía hilo de viñetas)
        r_cara = pygame.Rect(r.x + 8, r.y + 4, 46, r.height - 8)
        MC.cara(screen, r_cara, estado, j, mi, zoom=1.2)
        pygame.draw.rect(screen, M.PAPEL if elegido else M.TINTA, r_cara, 1)

        # Nombre, puesto y edad
        x_nom = r_cara.right + 10
        MC.nombre(screen, j.nombre_completo, (x_nom, r.y + 18), 20, 'negrita', color, 'midleft', 238, FC.minimo(14))
        sub_partes = [PS.puesto_de(j), f"{j.edad} años"]
        if getattr(j, 'pide_salir', False):
            sub_partes.append("Pide salir")
        elif getattr(j, 'transferible', False) and not prestado:
            sub_partes.append("En venta")
        M.texto(screen, " · ".join(sub_partes), (x_nom, r.y + 40), 15, 'texto',
                rojo if getattr(j, 'pide_salir', False) else segundo, 'midleft', 238, FC.minimo(14))

        # Media en caja
        MC.caja_media(screen, (R_LISTA.x + 312, r.centery - 15, 40, 30), j.overall, llena=not elegido, px=22)

        # Vencimiento
        if prestado:
            M.texto(screen, "A préstamo", (R_LISTA.x + 422, r.centery), 15, 'negrita', segundo, 'center', 112, FC.minimo(14))
        elif urgente:
            pill = pygame.Rect(R_LISTA.x + 366, r.centery - 14, 112, 28)
            pygame.draw.rect(screen, M.ROJO, pill)
            M.texto(screen, "¡SE VA GRATIS!", pill.center, 14, 'negrita', M.PAPEL, 'center', pill.width - 8, FC.minimo(14))
        else:
            M.texto(screen, f"{anios} años", (R_LISTA.x + 422, r.centery), 18, 'negrita', color, 'center', 100, FC.minimo(14))

        # Sueldo actual contra lo que pide para renovar
        sueldo = _num(getattr(j, 'salario', 0))
        pide = _sueldo_pedido(estado, j) if not prestado else salario_mercado(j)
        mal_pago = (not prestado) and sueldo < salario_mercado(j) * SUELDO_MINIMO_MORAL
        x_s, w_s = R_LISTA.x + 496, 210
        M.texto(screen, FC.dinero(sueldo), (x_s, r.y + 18), 18, 'negrita', color, 'midleft', 92, FC.minimo(14))
        if not prestado:
            M.texto(screen, "→", (x_s + 98, r.y + 18), 16, 'negrita', segundo, 'center')
            M.texto(screen, FC.dinero(pide), (x_s + w_s, r.y + 18), 18, 'negrita',
                    rojo if (mal_pago or pide > sueldo * 1.25) else segundo, 'midright', 96, FC.minimo(14))
        tope_s = max(1, sueldo, pide)
        # Barra inferior comparando sueldo actual (tinta/papel) frente a lo que pide (pista)
        r_b = pygame.Rect(x_s, r.y + 36, w_s, 8)
        pygame.draw.rect(screen, (72, 72, 72) if elegido else FC.SALMON_SUAVE, r_b)
        w_act = max(3, round(w_s * sueldo / tope_s))
        pygame.draw.rect(screen, rojo if mal_pago else (M.PAPEL if elegido else M.TINTA), (r_b.x, r_b.y, w_act, r_b.height))
        x_pide = r_b.x + min(w_s - 2, max(1, round(w_s * pide / tope_s)))
        pygame.draw.line(screen, M.ROJO_CLARO if elegido else M.ROJO, (x_pide, r_b.y - 2), (x_pide, r_b.bottom + 1), 2)

        # Botón renovar en un toque (no se registra en navegación direccional para mantener las flechas limpias)
        rb = rect_renovar_fila(i)
        if not prestado:
            M.boton(screen, rb, "RENOVAR", rb.collidepoint(mouse_pos),      # el único rojo es el de la ficha: lo pulsa Espacio
                    px=15, registrar=False)
        else:
            M.texto(screen, "Cedido", rb.center, 14, 'texto', segundo, 'center', rb.width)

    M.deslizador(screen, (R_LISTA.right - 10, FILA_CONTRATO_Y0, 6, FILAS_CONTRATOS * FILA_CONTRATO_H),
                 scroll, FILAS_CONTRATOS, len(orden), R_LISTA, lambda n: estado.__setitem__('contratos_scroll', n))
    M.texto(screen, f"{scroll + 1} a {min(len(orden), scroll + FILAS_CONTRATOS)} de {len(orden)}  ·  Clic en el elegido, Enter o V abre la ficha.",
            (R_LISTA.x + 14, R_LISTA.bottom - 14), 15, 'negrita', FC.SEPIA if en_finanzas else M.GRIS, 'midleft', R_LISTA.width - 28, FC.minimo(14))

    # ── Panel derecho: Nómina + Expediente de contrato del jugador elegido ──
    j = jugadores[sel]
    if en_finanzas:
        FC.hoja_prensa(screen, R_FICHA, M.PAPEL, barra_top=False)
    else:
        M.vineta(screen, R_FICHA)

    x, derecha = R_FICHA.x + 16, R_FICHA.right - 16
    ancho_d = derecha - x

    # Bloque superior en tinta: masa salarial contra el tope
    caja = pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.width, 102)
    pygame.draw.rect(screen, M.TINTA, caja)
    masa = masa_salarial(mi, estado)
    tope = int((D.definir_objetivo(estado) or {}).get('tope_salarial', 0) or 0)
    M.texto(screen, "SUELDOS AL AÑO", (x, caja.y + 18), 14, 'negrita', M.GRIS_CLARO, 'midleft')
    masa_vis = FC.contar(estado, 'masa_sal', masa)
    M.texto(screen, FC.dinero(masa_vis), (x, caja.y + 54), 46, 'titulo', M.PAPEL, 'midleft', 165, 26)
    if tope:
        libre = tope - masa
        M.texto(screen, f"Pasado {FC.dinero(-libre)}" if libre < 0 else f"Libre {FC.dinero(libre)}",
                (derecha, caja.y + 42), 18, 'negrita', M.ROJO_CLARO if libre < 0 else M.PAPEL,
                'midright', caja.width - 196, FC.minimo(14))
        M.texto(screen, f"Tope {FC.dinero(tope)}", (derecha, caja.y + 64), 15, 'texto', M.GRIS_CLARO, 'midright', 170)
        M.barra(screen, (x, caja.bottom - 18, ancho_d, 10), masa, tope,
                M.ROJO_CLARO if masa > tope else FC.SALMON_MEDIO, (60, 60, 60))
        EXP.registrar((x, caja.y + 8, ancho_d, 88), 'tope_salarial')

    # Retrato grande + identidad (clic en el retrato abre la ficha completa)
    banda = pygame.Rect(R_FICHA.x, caja.bottom, R_FICHA.width, 130)
    pygame.draw.rect(screen, FC.CREMA if en_finanzas else M.TONO, banda)
    pygame.draw.line(screen, FC.LINEA if en_finanzas else M.PISTA,
                     (banda.x, banda.bottom - 1), (banda.right, banda.bottom - 1), 1)
    dx_cara = round((1 - FC.entrada(estado, 'contrato_cara', j.id, 180)) * 18)
    MC.cara(screen, R_RETRATO_CONTRATO, estado, j, mi, zoom=1.06, dx=dx_cara)
    pygame.draw.rect(screen, M.ROJO if R_RETRATO_CONTRATO.collidepoint(mouse_pos) else M.TINTA, R_RETRATO_CONTRATO, 2)
    M.etiqueta(screen, "FICHA (V)", (R_RETRATO_CONTRATO.centerx, R_RETRATO_CONTRATO.bottom - 2), 14, M.TINTA, 'midbottom')

    tx = R_RETRATO_CONTRATO.right + 12
    tw = derecha - tx
    MC.nombre(screen, j.nombre_completo, (tx, banda.y + 24), 28, 'titulo', M.TINTA, 'midleft', tw, 18)
    FJ.chip_puesto(screen, (tx, banda.y + 44, 48, 24), PS.puesto_de(j))
    M.texto(screen, f"{j.edad} años · {j.overall}/{pot_texto(j)}", (tx + 56, banda.y + 56), 16, 'negrita',
            FC.SEPIA, 'midleft', tw - 56, FC.minimo(14))

    anios = _num(getattr(j, 'contrato_anios', 0))
    sueldo = _num(getattr(j, 'salario', 0))
    mercado = salario_mercado(j)
    pide = _sueldo_pedido(estado, j)
    prestado = getattr(j, 'prestamo', None)
    if prestado:
        etq_v, col_v = f"A préstamo ({prestado['dueno']})", FC.SEPIA
    elif anios <= 1:
        etq_v, col_v = "¡Vence este verano!", M.ROJO
    else:
        etq_v, col_v = f"Le quedan {anios} años", M.TINTA
    M.etiqueta(screen, etq_v, (tx, banda.y + 92), 15, col_v, 'midleft')

    # Comparación visual: sueldo actual contra lo que pide renovar
    y_cmp = banda.bottom + 18
    M.texto(screen, "Sueldo contra lo que vale" if prestado else "Sueldo contra lo que pide", (x, y_cmp), 21, 'titulo', M.TINTA, 'midleft', ancho_d, 16)
    tope_cmp = max(1, sueldo, pide, mercado)
    filas_cmp = (
        ("Cobra hoy", sueldo, M.TINTA),
        ("Pide renovar" if not prestado else "Valor salarial", pide if not prestado else mercado,
         M.ROJO if (not prestado and pide > sueldo) else FC.SALMON_MEDIO),
    )
    for ci, (etq_c, val_c, col_c) in enumerate(filas_cmp):
        cy = y_cmp + 26 + ci * 36
        M.texto(screen, etq_c, (x, cy), 16, 'negrita', FC.SEPIA, 'midleft', 170, FC.minimo(14))
        M.texto(screen, f"{FC.dinero(val_c)}/año", (derecha, cy), 18, 'negrita',
                M.ROJO if (ci == 1 and not prestado and val_c > sueldo * 1.2) else M.TINTA, 'midright', 160, FC.minimo(14))
        M.barra(screen, (x, cy + 12, ancho_d, 10), val_c, tope_cmp, col_c, FC.CREMA)

    # Cláusula y diferencia
    y_cl = y_cmp + 104
    pygame.draw.line(screen, FC.LINEA if en_finanzas else M.PISTA, (x, y_cl - 12), (derecha, y_cl - 12), 1)
    M.texto(screen, "Cláusula de salida", (x, y_cl), 16, 'texto', FC.SEPIA, 'midleft')
    M.texto(screen, FC.dinero(getattr(j, 'clausula', 0)), (derecha, y_cl), 19, 'negrita', M.TINTA, 'midright')
    EXP.registrar((x, y_cl - 12, ancho_d, 26), 'clausula')

    # Nota con el humor del juego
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

    r_nota = pygame.Rect(x, y_cl + 22, ancho_d, 56)
    pygame.draw.rect(screen, FC.CREMA if en_finanzas else M.TONO, r_nota)
    pygame.draw.rect(screen, M.ROJO if malo else M.TINTA, (r_nota.x, r_nota.y, 4, r_nota.height))
    ls_n, px_n = M.lineas_que_caben(nota, r_nota.width - 18, 16, 'negrita', 2, FC.minimo(14))
    for kn, ln in enumerate(ls_n):
        yc_n = r_nota.centery if len(ls_n) == 1 else r_nota.y + 16 + kn * 22
        M.texto(screen, ln, (r_nota.x + 12, yc_n), px_n, 'negrita', M.ROJO if malo else M.TINTA,
                'midleft', r_nota.width - 18, FC.minimo(14))

    rs = _rects_contratos()
    M.boton(screen, rs['renovar'], "RENOVAR (R)", rs['renovar'].collidepoint(mouse_pos), not prestado, principal=True)
    M.boton(screen, rs['transferible'], "NO VENDER (T)" if getattr(j, 'transferible', False) else "VENDER (T)",
            rs['transferible'].collidepoint(mouse_pos), not prestado, px=18)
    M.boton(screen, rs['ficha'], "VER FICHA", rs['ficha'].collidepoint(mouse_pos), px=18)
    M.boton(screen, rs['liberar'], "LIBERAR (L)", rs['liberar'].collidepoint(mouse_pos), px=18)


def _club_prestamo(estado: dict, quien, situacion: str):
    """Devuelve (nombre_otro_club, objeto_club, objeto_jugador_o_None) para mostrar escudo, cara y ficha."""
    mi = estado.get('mi_equipo')
    mi_nom = getattr(mi, 'nombre', '')
    if isinstance(quien, dict):
        otro_nom = quien.get('dueno') if quien.get('club') == mi_nom else quien.get('club') or quien.get('dueno') or ''
        # Busca al jugador por nombre para poder abrir su ficha si sigue activo
        jug_nom = str(quien.get('jugador') or '')
        jug = _buscar_jugador_por_nombre(estado, jug_nom)
        return otro_nom, DC.club_por_nombre(estado, otro_nom), jug
    p = getattr(quien, 'prestamo', None) or {}
    if situacion == "A PRÉSTAMO":
        otro_nom = p.get('dueno', '')
    else:
        otro_nom = next((eq.nombre for j_c, eq in _cedidos_seguros(estado) if j_c is quien), '')
    return otro_nom, DC.club_por_nombre(estado, otro_nom), quien


def _cedidos_seguros(estado: dict) -> list:
    try:
        from alpha_football import prestamos as PR
        return list(PR.cedidos(estado))
    except Exception as e:
        logger.error(f"No se pudieron leer los jugadores cedidos: {e}")
        return []


def _buscar_jugador_por_nombre(estado: dict, nombre_completo: str):
    """Encuentra a un jugador activo por su nombre completo (si se retiró o no existe, devuelve None)."""
    if not nombre_completo:
        return None
    try:
        from alpha_football.prestamos import _equipos
        for eq in _equipos(estado):
            for j in getattr(eq, 'jugadores', []) or []:
                if getattr(j, 'nombre_completo', '') == nombre_completo:
                    return j
        for j in estado.get('free_agents_list') or []:
            if getattr(j, 'nombre_completo', '') == nombre_completo:
                return j
    except Exception as e:
        logger.error(f"No se pudo buscar a '{nombre_completo}' para ficha de préstamo: {e}")
    return None


def _dibujar_prestamos(screen, estado, mouse_pos) -> None:
    mi = estado['mi_equipo']
    DC.hoja(screen, R_LISTA, M.PAPEL, banda_top=M.TINTA)
    filas = _filas_prestamos(estado)
    ini = _scroll_prestamos(estado, len(filas))
    if not filas:
        # Escena vacía con cancha y dos tarjetas accionables (traer o ceder)
        banda = pygame.Rect(R_LISTA.x, R_LISTA.y + 4, R_LISTA.width, 196)
        DC.cancha_verde(screen, banda.inflate(-40, -16))
        cartel = pygame.Rect(banda.centerx - 245, banda.centery - 48, 490, 96)
        pygame.draw.rect(screen, DC.VERDE_OSC, cartel)
        pygame.draw.rect(screen, DC.ACENTO, cartel, 2)
        M.texto(screen, "Nadie va ni viene", (cartel.centerx, cartel.y + 34), 42, 'titulo', M.PAPEL, 'center')
        M.texto(screen, "Sin entradas ni salidas a préstamo en este momento.",
                (cartel.centerx, cartel.y + 72), 16, 'negrita', DC.TIZA, 'center', cartel.width - 24, DC.minimo(14))

        # Dos tarjetas útiles con acción directa (el único botón rojo es ELEGIR A OTRO para Espacio)
        cards = (
            (pygame.Rect(R_LISTA.x + 24, banda.bottom + 20, 374, 290), "TRAER REFUERZO",
             "Pide a un jugador cedido sin pagar traspaso.",
             "Ve a Negociaciones, elige a uno y pulsa PRÉSTAMO. Negocias el reparto del sueldo.",
             R_PREST_BUSCAR, "IR A NEGOCIAR", False),
            (pygame.Rect(R_LISTA.x + 412, banda.bottom + 20, 384, 290), "CEDER A UNO TUYO",
             "Dale minutos a tus suplentes o jóvenes.",
             "En Jugadores, elige a uno y pulsa P para ponerlo en la vitrina y recibir ofertas.",
             R_PREST_CEDER, "IR A JUGADORES", False),
        )
        for rc, tit_c, sub_c, desc_c, rb, txt_b, prin_b in cards:
            pygame.draw.rect(screen, DC.HOJA_SUAVE, rc)
            pygame.draw.rect(screen, M.TINTA, (rc.x, rc.y, rc.width, 4))
            pygame.draw.rect(screen, DC.LINEA_SUAVE, rc, 1)
            M.texto(screen, tit_c, (rc.x + 18, rc.y + 30), 26, 'titulo', M.TINTA, 'midleft', rc.width - 36)
            M.texto(screen, sub_c, (rc.x + 18, rc.y + 62), 16, 'negrita', DC.VERDE_TINTA, 'midleft', rc.width - 36, DC.minimo(14))
            M.parrafo(screen, desc_c, (rc.x + 18, rc.y + 84, rc.width - 36, 120), 16, 'texto', M.TINTA)
            M.boton(screen, rb, txt_b, rb.collidepoint(mouse_pos), principal=prin_b, px=17)
    else:
        pygame.draw.rect(screen, DC.HOJA_SUAVE, (R_LISTA.x, R_LISTA.y + 4, R_LISTA.width, FILA_Y0 - R_LISTA.y - 6))
        _encabezado(screen, [("SITUACIÓN", 32, 'midleft'), ("JUGADOR", 184, 'midleft'), ("CLUB Y TRATO", 418, 'midleft')])
    visibles = filas[ini:ini + FILAS_PR]
    for idx_v, ((quien, _t, (situacion, nombre, detalle)), (fila, b)) in enumerate(zip(visibles, rects_prestamos(len(visibles)))):
        encima = fila.collidepoint(mouse_pos)
        pygame.draw.rect(screen, DC.HOJA_SUAVE if encima else (M.PAPEL if idx_v % 2 == 0 else (246, 250, 247)), fila)
        pygame.draw.line(screen, DC.LINEA_SUAVE, (fila.x, fila.bottom - 1), (fila.right, fila.bottom - 1), 1)
        llega = situacion == "A PRÉSTAMO"
        acordado = situacion in ("ACORDADO", "REGRESO ACORDADO")
        pill = pygame.Rect(30, fila.centery - 13, 144, 26)
        col_pill = DC.CESPED if llega else (DC.AMBAR if acordado else M.TINTA)
        pygame.draw.rect(screen, col_pill, pill)
        M.texto(screen, situacion, pill.center, 14, 'negrita', M.PAPEL, 'center', pill.width - 8, DC.minimo(14))

        otro_nom, otro_club, jug_obj = _club_prestamo(estado, quien, situacion)
        # Cara del jugador (clic en la fila abre ficha si sigue activo)
        r_cara = pygame.Rect(182, fila.y + 5, 38, fila.height - 10)
        MC.cara(screen, r_cara, estado, jug_obj, mi if llega else (otro_club or mi), zoom=1.22)
        pygame.draw.rect(screen, M.TINTA, r_cara, 1)
        MC.nombre(screen, nombre, (r_cara.right + 8, fila.centery - 9), 17, 'negrita', M.TINTA, 'midleft', 184, DC.minimo(14))
        sub_j = f"{PS.puesto_de(jug_obj)} · Media {jug_obj.overall}" if jug_obj is not None else "Pendiente de ventana"
        M.texto(screen, sub_j, (r_cara.right + 8, fila.centery + 11), 14, 'texto', DC.VERDE_TINTA, 'midleft', 184, DC.minimo(14))

        # Escudo del otro club al lado del detalle del trato
        x_det = 418
        if otro_nom:
            M.insignia(screen, otro_club or otro_nom, (x_det + 14, fila.centery), 28)
            x_det += 34
        renglones = M.lineas(detalle, b.x - x_det - 10, 15, maximo=2)
        for n, ln in enumerate(renglones):
            M.texto(screen, ln, (x_det, fila.centery + n * 18 - (len(renglones) - 1) * 9), 15, 'texto', M.TINTA, 'midleft', b.x - x_det - 10, DC.minimo(14))
        M.boton(screen, b, "CANCELAR" if isinstance(quien, dict) else "CONCLUIR", b.collidepoint(mouse_pos), px=16)
    if len(filas) > FILAS_PR:
        M.deslizador(screen, (R_LISTA.right - 10, FILA_Y0, 6, FILAS_PR * 53), ini, FILAS_PR, len(filas),
                     R_LISTA, lambda n: estado.__setitem__('prestamos_scroll', n))
    if filas:
        M.texto(screen, f"{ini + 1} a {ini + len(visibles)} de {len(filas)}  ·  Clic en un jugador abre su ficha. CONCLUIR lo devuelve.",
                (R_LISTA.x + 12, R_LISTA.bottom - 14), 14, 'negrita', DC.VERDE_TINTA, 'midleft', R_LISTA.width - 24, DC.minimo(14))

    # ── Panel derecho: En la vitrina ──
    DC.hoja(screen, R_FICHA, M.PAPEL, banda_top=None)
    cab_v = pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.width, 108)
    pygame.draw.rect(screen, M.TINTA, cab_v)
    pygame.draw.rect(screen, DC.ACENTO, (cab_v.x, cab_v.bottom - 4, cab_v.width, 4))
    x = R_FICHA.x + 16
    vitrina = _vitrina(estado)
    M.texto(screen, "En la vitrina", (x, cab_v.y + 28), 32, 'titulo', M.PAPEL, 'midleft', 240)
    M.texto(screen, len(vitrina), (cab_v.right - 18, cab_v.y + 42), 54, 'titulo', DC.ACENTO, 'midright')
    for k, ln in enumerate(M.lineas("Los tuyos que ofreces a préstamo. Si a un club le gusta uno, llega oferta.", cab_v.width - 96, 15, maximo=2)):
        M.texto(screen, ln, (x, cab_v.y + 52 + k * 20), 15, 'texto', DC.TIZA, 'midleft', cab_v.width - 96, DC.minimo(14))
    if not vitrina:
        caja_v = pygame.Rect(R_FICHA.x + 16, cab_v.bottom + 24, R_FICHA.width - 32, 160)
        pygame.draw.rect(screen, DC.HOJA_SUAVE, caja_v)
        pygame.draw.rect(screen, DC.LINEA_SUAVE, caja_v, 1)
        M.texto(screen, "Vitrina vacía", (caja_v.centerx, caja_v.y + 44), 28, 'titulo', M.TINTA, 'center')
        M.parrafo(screen, "Nadie quiere irse, o nadie se ha enterado. Elige a uno para darle minutos fuera.",
                  (caja_v.x + 16, caja_v.y + 72, caja_v.width - 32, 74), 16, 'texto', DC.VERDE_TINTA)
    for i, j in enumerate(vitrina[:FILAS_VITRINA]):
        b = rect_vitrina(i)
        fila = pygame.Rect(R_FICHA.x + 14, b.y - 6, R_FICHA.width - 28, 44)
        encima_v = fila.collidepoint(mouse_pos)
        pygame.draw.rect(screen, DC.HOJA_SUAVE if encima_v else M.PAPEL, fila)
        pygame.draw.rect(screen, M.TINTA, fila, M.BORDE_FINO)
        r_cv = pygame.Rect(fila.x + 4, fila.y + 4, 34, fila.height - 8)
        MC.cara(screen, r_cv, estado, j, mi, zoom=1.25)
        FJ.chip_puesto(screen, (r_cv.right + 6, fila.centery - 12, 42, 24), PS.puesto_de(j))
        MC.nombre(screen, j.nombre_completo, (r_cv.right + 54, fila.centery), 16, 'negrita', M.TINTA, 'midleft', b.x - r_cv.right - 98, DC.minimo(14))
        M.texto(screen, j.overall, (b.x - 10, fila.centery + 1), 24, 'titulo', DC.VERDE_TINTA, 'midright')
        M.boton(screen, b, "QUITAR", b.collidepoint(mouse_pos), px=15, registrar=False)
        navegacion.registrar(b, f"QUITAR {j.apellido}")
    if len(vitrina) > FILAS_VITRINA:
        M.texto(screen, f"y {len(vitrina) - FILAS_VITRINA} más: se quitan con P en Jugadores.", (x, R_FICHA.bottom - 94), 15, 'negrita', DC.VERDE_TINTA, 'midleft')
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
    estado.pop('plantilla_ficha_ext', None)


def _clic_prestamos(estado: dict, click) -> Optional[str]:
    filas = _filas_prestamos(estado)
    ini = _scroll_prestamos(estado, len(filas))
    visibles = filas[ini:ini + FILAS_PR]
    if not filas:
        if R_PREST_BUSCAR.collidepoint(click):
            return 'buscador_screen'
        if R_PREST_CEDER.collidepoint(click):
            _cambiar_tab(estado, 'jugadores')
            _avisar(estado, "Elige a uno y pulsa PRÉSTAMO (P).")
            return None
    for (quien, _t, (situacion, _nom, detalle)), (fila, b) in zip(visibles, rects_prestamos(len(visibles))):
        if b.collidepoint(click):
            from alpha_football.prestamos import cancelar_pendiente, terminar
            _avisar(estado, cancelar_pendiente(estado, quien) if isinstance(quien, dict) else terminar(estado, quien))
            return None
        if fila.collidepoint(click):
            otro_nom, otro_club, jug_obj = _club_prestamo(estado, quien, situacion)
            if jug_obj is not None:
                estado['plantilla_ficha_ext'] = (jug_obj, estado['mi_equipo'] if situacion == "A PRÉSTAMO" else (otro_club or otro_nom),
                                                 f"{situacion.capitalize()}: {detalle}")
            return None
    for i, j in enumerate(_vitrina(estado)[:FILAS_VITRINA]):
        b = rect_vitrina(i)
        fila = pygame.Rect(R_FICHA.x + 14, b.y - 6, R_FICHA.width - 28, 44)
        if b.collidepoint(click):
            from alpha_football.prestamos import alternar_lista
            alternar_lista(estado, j)
            return None
        if fila.collidepoint(click):
            estado['plantilla_ficha_ext'] = (j, estado['mi_equipo'], "En la vitrina de préstamos")
            return None
    if rect_ceder().collidepoint(click):
        _cambiar_tab(estado, 'jugadores')
        _avisar(estado, "Elige a uno y pulsa PRÉSTAMO (P).")
    return None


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
        elif isinstance(estado.get('plantilla_ficha_ext'), tuple):
            j_ext, cl_ext, det_ext = estado['plantilla_ficha_ext']
            FJ.dibujar_ventana(screen, j_ext, [('cerrar', "CERRAR (Esc)", None)], mouse_pos, det_ext, None, cl_ext or "Agente libre")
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
    if isinstance(estado.get('plantilla_ficha_ext'), tuple):
        if FJ.accion_ventana([('cerrar', "CERRAR (Esc)", None)], teclas, click):
            estado.pop('plantilla_ficha_ext', None)
        return None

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
            return _clic_prestamos(estado, click)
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
        if not contratos and R_VACIO_FILTRO.collidepoint(click):
            estado['plantilla_filtro'], estado['plantilla_scroll'] = '', 0
        return None
    if contratos and R_RETRATO_CONTRATO.collidepoint(click):
        return _accion(estado, 'ficha', jugadores, sel)
    if not contratos and R_RETRATO_JUGADOR.collidepoint(click):
        return _accion(estado, 'ficha', jugadores, sel)
    botones = _rects_contratos() if contratos else {k: r for k, r in _rects().items() if k not in ('orden', 'volver', 'prestamos')}
    clave = next((c for c, r in botones.items() if r.collidepoint(click)), None)
    if clave:
        return _accion(estado, clave, jugadores, sel)
    for i in range(min(visibles, len(orden) - scroll)):
        r_fila = rect_fila_contrato(i) if contratos else _rect_fila(i)
        if r_fila.collidepoint(click):
            idx_j = orden[scroll + i]
            if contratos and not getattr(jugadores[idx_j], 'prestamo', None) and rect_renovar_fila(i).collidepoint(click):
                estado['plantilla_sel'] = idx_j
                return _accion(estado, 'renovar', jugadores, idx_j)
            if contratos and click[0] < r_fila.x + 56:               # clic directo en la cara abre la ficha
                estado['plantilla_sel'] = idx_j
                return _accion(estado, 'ficha', jugadores, idx_j)
            if not contratos and click[0] < COLUMNAS[1][2] - 6:       # el número se cambia tocándolo
                estado['plantilla_sel'] = idx_j
                return _accion(estado, 'dorsal', jugadores, idx_j)
            if not contratos and COLUMNAS[2][2] <= click[0] <= COLUMNAS[2][2] + 46:  # clic en la cara abre ficha
                estado['plantilla_sel'] = idx_j
                return _accion(estado, 'ficha', jugadores, idx_j)
            if idx_j == sel:
                return _accion(estado, 'ficha', jugadores, sel)
            estado['plantilla_sel'] = idx_j
            break
    return None
