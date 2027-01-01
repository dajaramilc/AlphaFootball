# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — AYUDA CON LA TECLA H (overlay)
v3.9.0: registro de ayuda por pantalla + dibujo del overlay. main.py llama a manejar_evento() con
cada evento del frame (con la ayuda abierta los consume todos) y a dibujar() tras el render de la
pantalla y ANTES de la barra de atajos. Cada item es (rect, titulo, texto): el rect se recorta de la
sombra con borde rojo y un círculo numerado; la leyenda va en el lado con más espacio libre.
"""
from __future__ import annotations

from alpha_football.ui import botones_mando as PAD, rueda
import logging
from typing import Callable

import pygame

from alpha_football.ui import manga

from alpha_football.paises import COPAS_DEFECTO, nombre_copa

logger = logging.getLogger(__name__)

Item = tuple  # (pygame.Rect, titulo: str, texto: str)

POR_PAGINA = 10
PANTALLA = pygame.Rect(0, 0, 1280, 720)
ZONA_UTIL = pygame.Rect(0, 0, 1280, 698)       # v3.9.0: la barra de atajos ocupa y = 698-720
ANCHO_LEYENDA = 420
ANCHOS_LEYENDA = (420, 360, 310)     # v3.9.0: si no hay hueco de 420, se prueba más angosta
DORADO = (179, 0, 36)       # borde y número de cada zona explicada
BLANCO = (0, 0, 0)          # texto de la leyenda
AZUL = (84, 84, 84)         # texto secundario
FONDO_LEYENDA = (255, 255, 255, 255)
SIN_AYUDA = "Esta pantalla aún no tiene ayuda detallada. H / ESC para cerrar."

# v3.9.0: nombre de pantalla -> lista de items o función estado -> lista de items (se llena abajo)
AYUDA: dict[str, list | Callable[[dict], list]] = {}


# ════════════════════════════════════════════════════════════ motor

def items(nombre_pantalla: str, estado: dict) -> list:
    """v3.9.0: items de la pantalla (estáticos o calculados por estado), recortados a la ventana."""
    try:
        entrada = AYUDA.get(nombre_pantalla)
        if entrada is None:
            return []
        lista = entrada(estado or {}) if callable(entrada) else entrada
        salida = []
        for it in lista or []:
            try:
                r, titulo, texto = it
                r = pygame.Rect(r).clip(PANTALLA)
                if r.width > 0 and r.height > 0 and titulo and texto:
                    salida.append((r, str(titulo), str(texto)))
            except Exception:
                continue
        return salida
    except Exception as e:
        logger.error(f"No se pudieron calcular los items de ayuda de {nombre_pantalla}: {e}", exc_info=True)
        return []


def _paginas(n_items: int) -> int:
    return max(1, (n_items + POR_PAGINA - 1) // POR_PAGINA)


def _cerrar(estado: dict) -> None:
    estado['ayuda_abierta'] = False
    estado['ayuda_pagina'] = 0


def manejar_evento(estado: dict, ev, nombre_pantalla: str) -> bool:
    """v3.9.0: True si el evento lo consume la ayuda (main no lo pasa a la pantalla).
    Cerrada: solo consume H (y abre) si no hay un campo de texto activo. Abierta: consume todo
    menos QUIT; H/ESC cierran, ←/→ pasan de página."""
    try:
        tipo = getattr(ev, 'type', None)
        if not estado.get('ayuda_abierta'):
            if (tipo == pygame.KEYDOWN and ev.key == pygame.K_h
                    and not estado.get('texto_activo')):
                estado['ayuda_abierta'] = True
                estado['ayuda_pagina'] = 0
                return True
            return False
        if tipo == pygame.QUIT:
            return False
        if tipo == pygame.KEYDOWN:
            pad = getattr(ev, 'mando', None)
            atras = ev.key == pygame.K_LEFT or pad == 'LB'
            if ev.key in (pygame.K_h, pygame.K_ESCAPE):
                _cerrar(estado)
            elif atras or ev.key == pygame.K_RIGHT or pad in ('RB', 'A'):
                n = len(items(nombre_pantalla, estado))
                total = _paginas(n) + (1 if n else 0)              # la última es la de las teclas
                pag = int(estado.get('ayuda_pagina', 0) or 0) + (-1 if atras else 1)
                estado['ayuda_pagina'] = max(0, min(total - 1, pag))
        return True
    except Exception as e:
        logger.error(f"Error en el manejo de la ayuda: {e}")
        return bool(estado.get('ayuda_abierta'))


# ---------------------------------------------------------------- dibujo



def _fuente(tam: int, negrita: bool = False):
    return manga.fuente(tam, 'negrita' if negrita else 'texto')


def _envolver(partes: list, fuente, ancho: int) -> list:
    """Parte [(texto, color), ...] en líneas de palabras [(palabra, color), ...] que caben en `ancho`."""
    lineas, linea, x = [], [], 0
    esp = fuente.size(" ")[0]
    for texto, color in partes:
        for palabra in PAD.traducir(texto).split():
            w = fuente.size(palabra)[0]
            if linea and x + w > ancho:
                lineas.append(linea)
                linea, x = [], 0
            linea.append((palabra, color, w))
            x += w + esp
    if linea:
        lineas.append(linea)
    return lineas


def _bloques(pagina: list, inicio: int, fuente, ancho: int) -> list:
    """Cada item -> líneas envueltas de 'N · Título — texto' (título en dorado)."""
    return [_envolver([(f"{inicio + i + 1} · {t} —", DORADO), (x, BLANCO)], fuente, ancho)
            for i, (_r, t, x) in enumerate(pagina)]


_PANELES: dict = {}      # v3.9.0: caché de la posición elegida (rects de la página, alto)


def _elegir_panel(rects: list, alto: int, ancho: int = ANCHO_LEYENDA) -> tuple:
    """Hueco con menos solape: recorre posiciones en rejilla de 16 px y minimiza la fracción tapada de
    cada item (tapar la mitad de un panel grande es mejor que tapar entero un botón). Empate: derecha."""
    alto = min(alto, ZONA_UTIL.height - 24)
    clave = (tuple(tuple(r) for r in rects), alto, ancho)
    if clave in _PANELES:
        p, c = _PANELES[clave]
        return p.copy(), c
    xs = list(range(12, ZONA_UTIL.right - ancho - 11, 16)) + [ZONA_UTIL.right - ancho - 12]
    ys = list(range(12, ZONA_UTIL.bottom - alto - 11, 16)) + [ZONA_UTIL.bottom - alto - 12]
    mejor, mejor_costo = None, None
    for x in reversed(xs):
        for y in ys:
            p = pygame.Rect(x, y, ancho, alto)
            costo = 0.0
            for r in rects:
                c = p.clip(r)
                if c.width and c.height:
                    costo += (c.width * c.height) / max(1, r.width * r.height) + 0.05
                    if p.colliderect(pygame.Rect(r.x - 12, r.y - 12, 28, 28)):
                        costo += 0.6          # tapar el círculo numerado es peor que tapar el rect
                if mejor_costo is not None and costo >= mejor_costo:
                    break
            if mejor_costo is None or costo < mejor_costo - 1e-9:
                mejor, mejor_costo = p, costo
        if mejor_costo == 0:
            break
    if len(_PANELES) > 200:
        _PANELES.clear()
    _PANELES[clave] = (mejor, mejor_costo)
    return mejor.copy(), mejor_costo


def _circulo(screen, centro, n: int) -> None:
    pygame.draw.circle(screen, (255, 255, 255), centro, 15)
    pygame.draw.circle(screen, DORADO, centro, 13)
    s = _fuente(15, True).render(str(n), True, (255, 255, 255))
    screen.blit(s, s.get_rect(center=centro))


def dibujar(screen, nombre_pantalla: str, estado: dict) -> None:
    """v3.9.0: oscurece la pantalla, recorta y numera los items de la página y dibuja la leyenda."""
    try:
        lista = items(nombre_pantalla, estado)
        copia = screen.copy()
        sombra = pygame.Surface(PANTALLA.size, pygame.SRCALPHA)
        sombra.fill((0, 0, 0, 150))
        screen.blit(sombra, (0, 0))
        fuente = _fuente(16)

        if not lista:
            lineas = _envolver([(SIN_AYUDA, BLANCO)], fuente, 380)
            panel = pygame.Rect(0, 0, 420, 40 + len(lineas) * 20)
            panel.center = ZONA_UTIL.center
            _panel_fondo(screen, panel)
            _lineas(screen, lineas, fuente, panel.x + 20, panel.y + 20)
            return

        total = _paginas(len(lista)) + 1
        pag = max(0, min(total - 1, int(estado.get('ayuda_pagina', 0) or 0)))
        estado['ayuda_pagina'] = pag
        rueda.bloquear()
        rueda.zona(PANTALLA, pag, 1, total, lambda n: estado.__setitem__('ayuda_pagina', n), paso=1)
        if pag == total - 1:
            _pagina_teclas(screen, nombre_pantalla, estado, total)
            return
        inicio = pag * POR_PAGINA
        pagina = lista[inicio:inicio + POR_PAGINA]

        # agujeros: la zona de cada item se ve sin sombra, con borde dorado
        for r, _t, _x in pagina:
            screen.blit(copia, r, r)
            pygame.draw.rect(screen, DORADO, r, width=2)
        for i, (r, _t, _x) in enumerate(pagina):
            cx = max(14, min(PANTALLA.right - 14, r.x + 2))
            cy = max(14, min(PANTALLA.bottom - 14, r.y + 2))
            _circulo(screen, (cx, cy), inicio + i + 1)

        # leyenda
        alto_linea = 19
        rects_pag = [r for r, _t, _x in pagina]
        mejor = None
        for ancho in ANCHOS_LEYENDA:          # la más ancha sin solape; si todas tapan, la que menos
            bl = _bloques(pagina, inicio, fuente, ancho - 28)
            alto = 44 + sum(len(b) * alto_linea + 7 for b in bl) + 26
            if alto > ZONA_UTIL.height - 24:
                continue
            p, costo = _elegir_panel(rects_pag, alto, ancho)
            if mejor is None or costo < mejor[0] - 0.02:
                mejor = (costo, p, bl)
            if costo == 0:
                break
        if mejor is None:
            bl = _bloques(pagina, inicio, fuente, ANCHO_LEYENDA - 28)
            alto = 44 + sum(len(b) * alto_linea + 7 for b in bl) + 26
            mejor = (0, _elegir_panel(rects_pag, alto)[0], bl)
        _costo, panel, bloques = mejor
        _panel_fondo(screen, panel)
        titulo = _fuente(18, True).render("AYUDA", True, AZUL)
        screen.blit(titulo, (panel.x + 14, panel.y + 10))
        y = panel.y + 40
        for b in bloques:
            if y + len(b) * alto_linea > panel.bottom - 26:
                break
            _lineas(screen, b, fuente, panel.x + 14, y)
            y += len(b) * alto_linea + 7
        _pie(screen, panel, pag, total)
    except Exception as e:
        logger.error(f"No se pudo dibujar la ayuda de {nombre_pantalla}: {e}", exc_info=True)
    return None


def _pie(screen, panel: pygame.Rect, pag: int, total: int) -> None:
    from alpha_football.ui import teclas
    y = panel.bottom - 15
    con = PAD.NOMBRES.get(PAD.tipo())
    x = teclas.pista(screen, [con['B']] if con else ['H'], "Cerrar", panel.x + 14, y, 17, 14, AZUL, mando=bool(con))
    teclas.pista(screen, [con['LB'], con['RB']] if con else ['←', '→'], "Las teclas" if pag == total - 2 else f"Página {pag + 1} de {total}", x + 16, y, 17, 14, AZUL, mando=bool(con))


SIEMPRE = ((['K'], "Ir a cualquier pantalla, club o jugador"), (['M'], "Correo"), (['O'], "Opciones"), (['H'], "Esta ayuda"), (['Esc'], "Volver"),
           (['Flechas'], "Mover el foco"), (['Enter'], "Pulsar lo enfocado"),
           (['+', '−'], "Volumen de la música"), (['Ctrl+S'], "Otra canción"))


def _pagina_teclas(screen, nombre_pantalla: str, estado: dict, total: int) -> None:
    """La última página: todas las teclas de la pantalla y las que sirven en todas."""
    from alpha_football.ui import atajos, manga as M, navegacion, teclas
    mando = estado.get('dispositivo') in atajos.NOMBRES_MANDO
    aqui = [p for p in atajos.partes(nombre_pantalla, estado) if p[1] and not p[1].startswith("Ayuda") and p[0] != ['ESC']]
    rojo = navegacion.boton_rojo(estado, nombre_pantalla)
    if rojo and rojo[1] and not mando:
        aqui.insert(0, (['Espacio'], atajos._corto(rojo[1])))
    columnas = [("En esta pantalla", aqui)]
    if not mando and estado.get('mi_equipo'):
        ya = {tuple(k) for k, _t in aqui}
        columnas.append(("En todas", [p for p in SIEMPRE if tuple(p[0]) not in ya]))
    largo = max(len(ps) for _t, ps in columnas)
    alto = min(620, 96 + largo * 34)
    panel = pygame.Rect(0, 0, 430 * len(columnas) + 40, alto)
    panel.center = ZONA_UTIL.center
    _panel_fondo(screen, panel)
    for i, (titulo, ps) in enumerate(columnas):
        x = panel.x + 26 + i * 430
        M.texto(screen, titulo, (x, panel.y + 30), 30, 'titulo', BLANCO, 'midleft')
        paso = min(34, (alto - 96) // max(1, largo))
        ancho = max([sum(teclas.ancho(k, 24, mando) + 3 for k in ks) for ks, _t in ps] + [0])
        for n, (ks, t) in enumerate(ps):
            y = panel.y + 72 + n * paso
            fin = teclas.pista(screen, ks, '', x, y, 24, 17, BLANCO, ks == ['Espacio'], mando)
            M.texto(screen, t, (x + ancho + 10 if ks else fin, y), 18, 'texto', BLANCO, 'midleft', 400 - ancho, 14)
    _pie(screen, panel, total - 1, total)


def _panel_fondo(screen, panel: pygame.Rect) -> None:
    fondo = pygame.Surface(panel.size, pygame.SRCALPHA)
    fondo.fill(FONDO_LEYENDA)
    screen.blit(fondo, panel.topleft)
    pygame.draw.rect(screen, BLANCO, panel, width=3)


_PALABRAS: dict = {}      # v3.9.0: caché de palabras renderizadas (la leyenda se dibuja cada frame)


def _lineas(screen, lineas: list, fuente, x0: int, y: int) -> None:
    esp = fuente.size(" ")[0]
    for linea in lineas:
        x = x0
        for palabra, color, w in linea:
            clave = (palabra, color, id(fuente))
            s = _PALABRAS.get(clave)
            if s is None:
                if len(_PALABRAS) > 4000:
                    _PALABRAS.clear()
                s = _PALABRAS[clave] = fuente.render(palabra, True, color)
            screen.blit(s, (x, y))
            x += w + esp
        y += 19


# ════════════════════════════════════════════════════════════ contenido por pantalla
# v3.9.0: las entradas se registran debajo, pantalla por pantalla.

R = pygame.Rect


def _union(rects) -> pygame.Rect:
    """v3.9.0: rect que abarca una grilla/lista de rects (vacío -> rect nulo, que items() descarta)."""
    rects = [pygame.Rect(r) for r in rects if r is not None]
    if not rects:
        return R(0, 0, 0, 0)
    u = rects[0].unionall(rects[1:]) if len(rects) > 1 else rects[0]
    return u.clip(ZONA_UTIL)


# ---------------------------------------------------------------- menú principal (por paso)
def _ayuda_crear_club(paso: str) -> list:
    from alpha_football.ui import crear_club_screen as C
    partes = {
        'club_historia': [(_union(C.rects_historias()), "Historias",
                           "Cada una fija plata, plantilla, cantera, hinchada, paciencia y patrocinadores."),
                          (C.R_HISTORIA, "La historia elegida", "Lo que trae y en qué división puede empezar.")],
        'club_nombre': [(_union(C.rect_campo(i) for i in range(4)), "Datos del club",
                         "Clic o Enter para escribir. Tab pasa de campo."),
                        (C.R_PREVIA, "Así se ve", "El escudo y el nombre, en vivo.")],
        'club_escudo': [(_union(C.rects_siluetas() + C.rects_repartos() + C.rects_motivos()), "Escudo",
                         "Silueta, reparto de colores y motivo."),
                        (_union(C.rects_colores() + C.rects_disenos()), "Uniforme",
                         "Elige qué color cambias y el diseño de la camiseta."),
                        (C.R_VISTA, "Vista previa", "Escudo, camiseta titular y alterna, en vivo.")],
        'club_plaza': [(_union(C.rects_divisiones()), "División",
                        "Un club pobre solo puede empezar en la última división."),
                       (_union(C.rects_plazas()), "La plaza", "El club que eliges desaparece y entra el tuyo.")],
        'club_rivales': [(_union(C.rects_rivales(k, 12, 2)[i] for k in (0, 1) for i in range(12)), "Candidatos",
                          "Hasta tres rivales de tu país."),
                         (_union(C.rects_elegidos()), "Tus enemigos", "El primero es el clásico. Pulsa otro y sube.")],
        'club_numeros': [(_union(r for i in range(6) for r in C.rect_control(i)), "Controles",
                          "Se ajustan dentro de lo que permite la historia."),
                         (_union(C.rects_metas(5)), "La meta", "Lo que te va a exigir la directiva en liga.")],
        'club_resumen': [(C.R_SIGUIENTE, "Fundar el club", "Arma la liga con tu club y pasa a crear tu DT.")],
    }
    fin = [] if paso == 'club_resumen' else [
        (C.R_YA, "Fundar ya", "Salta al resumen: todo trae un valor puesto (tecla F)."),
        (C.R_SIGUIENTE, "Siguiente", "Sigue al próximo paso.")]
    return [(_union(C.rects_migas()), "Los pasos", "Clic en cualquiera para ir: nada de lo elegido se pierde.")] \
        + partes.get(paso, []) + [(C.R_VOLVER, "Volver", "Al paso anterior (también ESC).")] + fin


def _ayuda_menu(estado: dict) -> list:
    from alpha_football.ui import menu as M
    paso = estado.get('menu_step', 'main')
    camino = (_union(M.menu_pasos.rects_migas(3 if paso.startswith('amistoso') else 4)), "El camino",
              "Los pasos ya hechos: clic para volver a cambiar lo elegido.")
    if paso.startswith('club_'):
        return _ayuda_crear_club(paso)
    if paso in ('select_country', 'amistoso_country'):
        amis = paso == 'amistoso_country'
        return [
            (_union(M.rects_paises()), "Países",
             "Elige el país " + ("del equipo del amistoso." if amis else "donde empezar tu carrera.")
             + " Flechas para moverte, Enter para elegir."),
            (M.R_INFO_PAIS, "Información", "El país señalado: sus dos ligas, su copa y los clubes de 1ª."),
            (M.R_ACCION, "Elegir país", "Pasa a la división del país señalado."),
            (M.R_VOLVER_ABAJO, "Volver", "Regresa al paso anterior (también ESC)."),
        ]
    if paso in ('select_division', 'amistoso_division'):
        from alpha_football.paises import tiene_2a
        elegido = estado.get('amistoso_country_id' if paso == 'amistoso_division' else 'selected_country_id')
        d1, d2 = (*M.rects_division(paso == 'amistoso_division', 2 if tiene_2a(elegido) else 1), None)[:2]
        return [
            camino,
            (d1, "1ª División", "Liga principal del país: más nivel y presupuesto, pelea por copas. ← → y Enter."),
        ] + ([(d2, "2ª División", "Categoría de ascenso: plantillas más modestas; el objetivo es subir a 1ª.")]
             if tiene_2a(elegido) else []) + [
            (M.R_VOLVER_ABAJO, "Volver", "Regresa a la elección de país (también ESC)."),
        ] + ([] if paso == 'amistoso_division' else
             [(M.menu_pasos.R_CREAR_DIVISION, "Crea tu propio club", "Un club nuevo, a tu gusto, toma la plaza de uno.")])
    if paso == 'select_team':
        liga = estado.get('selected_liga_obj')
        n = len(getattr(liga, 'equipos', []) or []) or 2
        return [
            (_union(M.rects_equipos(n)), "Clubes", "Clic en un club para dirigirlo. Pasa el mouse para ver su ficha."),
            (M.R_INFO_CLUB, "Ficha del club", "Camiseta, figura, presupuesto, prestigio y lo que pide la directiva."),
            camino, (M.R_ACCION, "Dirigir este club", "Elige el club señalado y pasa a crear tu DT."),
            (M.R_EQUIPO_VOLVER, "Volver", "Regresa a la elección de división."),
            (M.menu_pasos.R_EQUIPO_CREAR, "Crear mi club", "Funda un club nuevo en lugar de uno de estos (tecla C)."),
        ]
    if paso == 'dt_setup':
        return [
            (M.R_DT_NOMBRE, "Nombre del DT", "Clic y escribe tu nombre. Mientras escribes, H escribe la letra."),
            (_union(M.rects_nacionalidades()), "Nacionalidad", "Elige una nacionalidad sugerida con un clic."),
            (M.R_DT_NAC_LIBRE, "Otra nacionalidad", "Clic y escribe cualquier otra nacionalidad."),
            camino,
            (M.R_DT_CONFIRMAR, "Siguiente", "Con nombre y nacionalidad listos, eliges la cara de tu técnico y empiezas."),
            (M.R_DT_VOLVER, "Volver", "Regresa a la elección de club."),
        ]
    if paso == 'load_slots':
        slots = M.rects_slots_carga()
        return [
            (_union(r for r, _d in slots), "Slots", "Clic en un slot ocupado para cargar esa partida."),
            (_union(M.menu_pasos.rects_copias()), "Copias", "Las copias anteriores de cada slot, con fecha (tecla C)."),
            (_union(d for _r, d in slots), "Borrar", "Borra la partida del slot (pide confirmación). Tecla Supr."),
            (M.R_ACCION, "Cargar partida", "Carga el slot señalado (Enter)."),
            (M.R_CARGA_VOLVER, "Volver", "Regresa al menú principal."),
        ]
    if paso == 'amistoso_teams':
        liga = estado.get('amistoso_liga')
        n = len(getattr(liga, 'equipos', []) or []) or 2
        return [
            (_union(M.rects_equipos(n, amistoso=True)), "Equipos",
             "Elige primero el local y luego el visitante del amistoso."),
            (M.R_INFO_CLUB, "Ficha y cara a cara", "El equipo señalado y el duelo que se está armando."),
            (M.R_AMIS_OTRO_PAIS, "Otro país", "Cambia de país sin perder el equipo ya elegido."),
            (M.R_AMIS_VOLVER, "Volver", "Regresa a la elección de división."),
        ]
    textos = {
        'continuar': "Sigue la partida que guardaste hace menos, sin pasar por la lista.",
        'nueva': "Empieza una carrera: país, división, club y tu DT.",
        'cargar': "Continúa una partida guardada en uno de los 5 slots.",
        'amistoso': "Juega un partido suelto entre dos equipos cualesquiera.",
        'torneo': "Copa Alpha: crea tu propio torneo personalizado.",
        'retos': "Retos: situaciones ya armadas, con medallas. No tocan tu carrera.",
        'editor': "Edita equipos, jugadores y nombres de ligas de la base de datos.",
        'opciones': "Volumen, música y descargas de canciones.",
        'salir': "Cierra el juego.",
    }
    return [(rect, nombre, textos[accion]) for nombre, rect, accion in M.botones_main()]


AYUDA['menu'] = _ayuda_menu


# ---------------------------------------------------------------- hub (league_screen, por pestaña)
_TEXTO_TARJETA = {
    'team_screen': "Elige el once, el banco, la formación, el estilo, la mentalidad y las órdenes.",
    'plantilla_screen': "Tus jugadores con su ficha, y las pestañas de entrenamiento, contratos y préstamos.",
    'cantera_screen': "Juveniles del club: planes, mentores, liga juvenil, captación y los que salieron de la casa.",
    'estadio_screen': "Tu estadio en 3D: gíralo, cámbiale el nombre y mira cómo quedaría en cada nivel.",
    'ciudad_screen': "Estadio, clínica, academia y más: construye y mejora las instalaciones de tu club.",
    'crecimiento_screen': "Qué tan grande es tu club: los cinco pilares, su historia y los demás clubes de tu liga.",
    'calendario_screen': "Tus partidos de liga y copa con su fecha real. Van con 3 días entre sí: si chocan, uno se reprograma.",   # v0.4.11.0
    'buscador_screen': "Busca jugadores de todas las ligas por nombre, posición y rangos, y negocia su fichaje.",
    'mira_screen': "Tus tratos en una lista: ofertas recibidas y enviadas, lo firmado, lo que se cayó y tus favoritos.",
    'favoritos_screen': "Tu lista de jugadores seguidos: búscalos y negocia su fichaje cuando quieras.",
    'ofertas_screen': "Ofertas que otros clubes hacen por tus jugadores: acepta, rechaza o contraoferta.",
    'historial_pases_screen': "Todos los traspasos de la temporada en las ligas y los tuyos.",
    'ojeador_screen': "Tres fichajes recomendados por tu ojeador en cada ventana de pases.",
    'correo_screen': "Mensajes de la directiva, jugadores y otros clubes. El número rojo son los no leídos.",
    'chat_screen': "El celular del técnico: un chat por persona. Arriba salen los que esperan tu respuesta.",
    'notificaciones_screen': "Mensajes de jugadores y presidente a la izquierda; correo del club a la derecha. Últimos 5 de cada uno.",   # v0.4.10.0
    'noticias_screen': "Titulares vigentes y su detalle; el punto rojo = sin leer. Marca GANGA, TRAICIÓN, RÉCORD...",   # v0.4.23.0; v0.4.27.0
    'stats_screen': "Goleadores, asistidores, vallas invictas y mejores notas de la liga y tu equipo.",
    'copa_screen': "Tu copa internacional: fase de liga o grupos, llaves y estadísticas.",
    'copa_nacional_screen': "La llave de la copa de cada país: tu camino va resaltado.",
    'momentos_screen': "Los grandes momentos de tu carrera, para volver a verlos.",
    'rivales_screen': "Tu historial contra cada club, con los clásicos y los enemigos primero.",
    'career_screen': "Tus temporadas anteriores, títulos y récords como DT.",
    'album_screen': "Todos los jugadores que has tenido y lo que hicieron contigo.",
    'otras_ligas_screen': "Tablas y resultados de las demás ligas y sus copas, en vivo.",
    'objetivos_screen': "Lo que exige la directiva esta temporada y su confianza en ti.",
    'contrato_dt_screen': "Tu sueldo, años de contrato, patrimonio y la renovación con el club.",
    'economia_screen': "Elige cómo se maneja la plata de esta carrera: holgada, realista o estricta.",
    'tecnico_screen': "La cara de tu técnico: tez, forma, peinado, barba, edad y más.",
    'ofertas_dt_screen': "Clubes que te quieren como DT. El número rojo son las ofertas vigentes.",
    'finanzas_screen': "Ingresos, gastos, masa salarial y saldo del club.",
    'patrocinios_screen': "Tus 3 patrocinadores, sus objetivos y las ofertas para firmar, negociar o rechazar.",
    'contratos': "Salarios y vencimientos de tu plantilla ordenados por contrato, para renovar.",
    'entrenamiento': "Cuánto entrenan, en qué se enfoca cada línea y quién estudia un curso especial.",
}
_TEXTO_PESTANA = {
    'inicio': "Tu próximo rival, JUGAR, noticias, jornada y tu club.",
    'direccion': "Formación, plantilla, cantera, calendario y entrenamiento.",
    'negociaciones': "Fichajes, ofertas recibidas, historial de pases y ojeador.",
    'oficina': "Notificaciones, noticias, estadísticas, copas, carrera, el tamaño del club, otras ligas, objetivos y tu contrato.",
    'finanzas': "Resumen económico, contratos y patrocinios.",
    'opciones': "Volumen, música y GUARDAR PARTIDA (tecla O desde cualquier pantalla).",
}


_NOMBRE_PESTANA = {'direccion': "Dirección de equipo", 'negociaciones': "Negociaciones", 'oficina': "Oficina",
                   'finanzas': "Finanzas"}


def _ayuda_hub(estado: dict) -> list:
    from alpha_football.ui import league_screen as L
    if estado.get('dialogo_salir'):
        return [
            (L.R_DIALOGO_SALIR, "¿Salir al menú?", "Confirma si quieres dejar la partida y volver al menú principal."),
            (L.R_SALIR_GUARDAR, "Guardar y salir", "Guarda en tu slot y vuelve al menú."),
            (L.R_SALIR_SIN, "Salir sin guardar", "Vuelve al menú perdiendo lo no guardado."),
            (L.R_SALIR_CANCELAR, "Cancelar", "Cierra este diálogo y sigue en el hub (también ESC)."),
        ]
    tab = estado.get('hub_tab') if estado.get('hub_tab') in L.PESTANAS else 'inicio'
    barra = L._rects_barra()
    its = []
    if tab == 'inicio':
        prev, nxt = L._rects_jornada()
        its += [
            (_union(barra), "Barra de menú", "Pestañas del hub: ← → para moverte, Enter para abrir. OPCIONES (tecla O) trae GUARDAR."),
            (L.R_SOBRE, "Correo", "El número rojo son los mensajes sin leer. Clic o tecla M para abrir el correo."),
            (L.R_RIVAL, "Tu próximo rival", "Contra quién y cuándo juegas, su puesto, su DT, su figura y la media de los dos onces."),
            (L.R_TABLA, "Panel", "Abre en NOTICIAS; las pestañas lo cambian a la liga (tu club en negro), la copa o tus partidos."),
            (_union([L.rect_tab_tabla('liga'), L.rect_tab_tabla('copa')]), "LIGA / COPA",
             "Liga o tu copa (fase de liga, grupos o llaves). Si no la juegas, VER COPA abre Otras ligas › Copas."),   # v0.4.26.0; v0.4.27.0: llaves
            (L.rect_tab_tabla('noticias'), "NOTICIAS", "La más reciente en grande; cada 5 s corren a las viejas y reinician al parar (N). Clic: ver."),
            (L.rect_tab_tabla('partidos'), "PARTIDOS", "Tus partidos jugados, de liga y copa. Rueda del mouse o ▲ ▼ para desplazarte."),
            (L.R_JUGAR, "JUGAR", "Juega el partido del día. Sin partido es CONTINUAR: los días pasan hasta tu partido, una oferta o un evento."),   # v0.4.14.1
            (L.R_DIA, "+1 DÍA", "Avanza un solo día (tecla D). Solo aparece cuando hoy no hay partido."),
            (L.R_HORA, "AVANZAR 1 HORA", "Solo el último día de fichajes (Enter). Muy justo de hora, un trato aún entra y cierra el mercado."),   # v0.4.26.0
            (L.R_CERRAR, "CERRAR MERCADO", "Cierra el mercado antes de las 0 horas (tecla C); pide confirmación."),
            (_union([L.R_PEND_CAB] + L.rects_pendientes()), "Pendientes",
             "Lo que pide atención: lesiones, ofertas, correo, contratos, entrenamiento. Cada línea lleva a su pantalla."),
            (L.R_COPA_LINEA, "Tu copa", "Cómo vas en la copa internacional y contra quién sigue."),
            (L.R_JORNADA, "Jornada", "Partidos de la jornada. < > cambian de fecha; R abre los resultados."),
            (_union([prev, nxt]), "< >", "Jornada anterior / siguiente en el panel."),
            (L.R_CLUB, "Tu club", "Saldo, plantilla, confianza, nota de DT, objetivo, goleador y forma: tus últimos 5 partidos, con copas."),
            (_union(barra), "Salto rápido",
             "Ctrl+K (o pulsar la palanca derecha) y escribe: vas a cualquier pantalla, jugador o club."),
        ]
        return its
    rects = L.rects_de_pestana(tab)
    its.append((_union(barra), "Barra de menú",
                "Pestañas del hub: ← → para moverte, Enter para abrir. ESC vuelve a INICIO."))
    for i, clave in enumerate(k for k, *_ in L.BARRA_MENU):
        if clave == tab:
            its.append((barra[i], "Pestaña " + _NOMBRE_PESTANA.get(clave, clave.title()),
                        _TEXTO_PESTANA.get(clave, "Pestaña del hub.")))
    for (titulo, _sub, destino), r in zip(L.TARJETAS.get(tab, []), rects):
        its.append((r, (titulo[0] + titulo[1:].lower()).replace(" dt", " DT"), _TEXTO_TARJETA.get(destino, "Abre esta sección.")
                    + ("" if len(_TEXTO_TARJETA.get(destino, "")) > 80 else " ↑ ↓ y Enter.")))
    return its


AYUDA['league_screen'] = _ayuda_hub


# ---------------------------------------------------------------- historial de carrera
def _ayuda_carrera(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import career_screen as C
    return [
        (C.R_VOLVER, "Volver", "Regresa al hub (también ESC, Retroceso o Enter)."),
        (C.R_LOGROS, "Logros", "Hitos del DT: los obtenidos con su temporada y jornada, y los que faltan (tecla L)."),
        (C.R_RIVALES, "Rivales", "Cómo te ha ido contra cada club, clásicos y enemigos primero (tecla R)."),
        (C.R_TOTALES, "La vitrina", "Una copa por clase y las veces que la ganaste. La medalla también abre los logros. Abajo, tus números."),
        (C.R_BALON_ORO, "Premios", "Balón de Oro y Sudamericano del Año. Clic en la cara (o V) abre la ficha; en rojo, si es de los tuyos."),
        (C.R_TEMPORADAS, "Temporada por temporada", "Puntos, puesto, goles, quién ganó la liga y hasta dónde llegaste en la copa. ↑ ↓ o rueda."),
    ]


AYUDA['career_screen'] = _ayuda_carrera


def _ayuda_rivales(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import manga as M, rivales_screen as R
    return [
        (R.R_LISTA, "Los rivales", "Clásicos y enemigos arriba. La barra: ganados en negro, empates en café y perdidos en rojo."),
        (R.R_DUELO, "Cara a cara", "Tus victorias contra las suyas. Clic en una figura abre su ficha (V, la del rival)."),
        (pygame.Rect(R.R_FICHA.x, R.R_DUELO.bottom, R.R_FICHA.width, R.R_FICHA.bottom - R.R_DUELO.bottom), "Los últimos", "Los últimos diez partidos contra él, el más nuevo primero."),
        (M.R_VOLVER, "Volver", "Regresa al historial de carrera (también ESC)."),
    ]


AYUDA['rivales_screen'] = _ayuda_rivales


def _ayuda_momentos(estado):
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import manga as M, momentos_screen as MS
    return [
        (MS.R_GRANDE, "La foto elegida", "Clic, Enter o el botón la vuelven a contar. Si el protagonista sigue jugando, V abre su ficha."),
        (_union(MS._carta(i) for i in range(MS.POR_PAGINA)), "Tus fotos", "Títulos, fichajes, debuts, cifras y despedidas, lo nuevo primero. Av Pág y Re Pág pasan de página."),
        (M.R_VOLVER, "Volver", "Regresa a la oficina (también ESC)."),
    ]


AYUDA['momentos_screen'] = _ayuda_momentos
AYUDA['momento_screen'] = lambda estado: [
    (pygame.Rect(40, 40, 1200, 420), "La escena", "Un momento grande de tu carrera, contado en una a cuatro escenas. Cada título se celebra distinto."),
    (pygame.Rect(40, 480, 800, 180), "Pasar", "Enter, espacio o clic completa la viñeta y sigue con la otra."),
    (pygame.Rect(880, 480, 360, 180), "Saltar", "ESC la cierra. Queda guardada en Oficina, Momentos, para verla cuando quieras."),
]


# ---------------------------------------------------------------- opciones (principal / playlist)
def _ayuda_opciones(estado: dict) -> list:
    from alpha_football.ui import options_screen as O
    r = O.rects_opciones()
    if estado.get('opt_view') == 'playlist':
        r = {**r, **O.opciones_musica.rects()}
        return [
            (r['input'], "Buscar o pegar", "Escribe el nombre de la canción o pega su enlace con Ctrl+V."),
            (r['descargar'], "Buscar o bajar", "Busca por nombre o baja el enlace (también Enter en el campo)."),
            (r['resultados'], "Resultados", "Elige uno y se baja solo."),
            (r['carpeta'], "Tus archivos", "Abre la carpeta: lo que copies ahí entra a la lista."),
            (r['canciones'], "Lo que suena", "Poner la toca ya. Quitar pide un segundo toque; una tuya se borra del disco."),
            (_union([r['prev'], r['next'], r['recuperar']]), "Páginas", "Pasa de página (← →) o recupera las canciones del juego."),
            (r['volver'], "Volver", "Regresa a las opciones (también ESC)."),
        ]
    return [
        (r['volumen'], "Volumen de la música", "Toca o arrastra las barras. ← → lo ajustan; también - y + en cualquier pantalla."),
        (r['efectos'], "Volumen de los efectos", "El del menú, el silbato, la tribuna y el grito de gol. Va aparte del de la música."),
        (r['mute'], "Silenciar", "Calla la música o la devuelve a como estaba (tecla M, solo aquí). − y + la mueven de 10 en 10."),
        (r['pantalla'], "Pantalla completa", "Alterna entre ventana y pantalla completa."),
        (r['texto_grande'], "Texto grande", "Agranda la letra chica en todo el juego."),
        (r['daltonicos'], "Daltónicos", "Lo que va mal o el puesto ajeno llevan trama, puntos o letra además del color."),
        (r['animaciones'], "Menos movimiento", "Sin transiciones, temblores ni parpadeos."),
        (r['explicaciones'], "Explicaciones", "El cartel que explica un dato al dejar el ratón quieto encima."),
        (r['sonidos'], "Sonidos", "Los efectos del menú y el grito de gol de la hinchada. Su volumen va aparte."),
        (r['importar'], "Agregar música", "Busca por nombre, pega un enlace o copia tus archivos."),
        (r['siguiente'], "Siguiente", "Pasa a otra canción (Ctrl+S o Mayús+S en cualquier pantalla)."),
        (r['volver'], "Volver", "Regresa a la pantalla anterior (también ESC)."),
        (r['playlist'], "Ver playlist", "La lista de lo que suena: las tuyas y las del juego."),
    ] + ([(r['guardar'], "Guardar", "Guarda la partida en uno de los 5 slots (solo en carrera).")]
         if 'guardar' in O.items_opciones(estado) else [])


AYUDA['options_screen'] = _ayuda_opciones


# ---------------------------------------------------------------- prepartido (menú / resultado instantáneo)
def _ayuda_prepartido(estado: dict) -> list:
    from alpha_football.ui import prepartido_screen as P
    res = estado.get('prepartido_resultado')
    if res:
        pen = res.get('penales') if isinstance(res, dict) else None
        r = P.rects_resultado(bool(pen and pen.get('secuencia')))
        its = [(r['marcador'], "Marcador", "Resultado final del partido simulado."),
               (r['goles'], "Cómo fue", "Goles, tarjetas, lesiones y cambios por minuto. ↑ ↓ desplazan.")]
        if 'penales' in r:
            its.append((r['penales'], "Penales", "Cobradores y secuencia de la tanda: punto negro = gol, cruz roja = falla."))
        its.append((r['continuar'], "Continuar", "Pasa a las notas y la tabla (también Enter)."))
        return its
    b = P.botones_menu()
    if estado.get('revision_once'):
        return [(P.R_PREVIA, "Revisión del once", "Arreglar cambia solo a los señalados; Jugar así sigue; Volver (ESC) cierra.")]
    return [
        (P.R_CARTEL, "Enfrentamiento", "La figura de cada equipo, la media de su once, la fecha y si es clásico."),
        (b[0][1], "Jugar en vivo", "Juega el partido minuto a minuto con cambios y táctica. Tecla 1."),
        (b[1][1], "Simular", "Resultado instantáneo sin ver el partido. Tecla 2."),
        (b[2][1], "Dirección de equipo", "Ajusta once, banco, formación y táctica antes de jugar. Tecla 3."),
        (b[3][1], "Once rival", "Mira la alineación probable del rival. Tecla 4."),
        (_union(P.rects_tacticas()), "Tácticas guardadas", "Pone de una vez once, formación, estilo y órdenes guardados en Dirección. Teclas 5 a 7."),
        (P.R_ESTADIO, "Ver estadio", "Mira en 3D dónde se juega y vuelve aquí. Tecla V."),
        (b[4][1], "Volver", "Regresa al hub sin jugar (también ESC). ↑ ↓ y Enter recorren los botones."),
        (P.R_PREVIA, "La previa", "Últimos cinco resultados, DT y estilo. Debajo: árbitro, clima, si es ENEMIGO, su lado flojo y tus cansados."),
        (P.R_ESPERAMOS, "Cómo los esperamos", "Lo que cree tu cuerpo técnico: cómo saldrán y qué podría hacerles daño. Sin garantías."),
    ]


AYUDA['prepartido_screen'] = _ayuda_prepartido


# ---------------------------------------------------------------- ofertas recibidas (con / sin contraoferta)
def _ayuda_ofertas(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import ofertas_screen as O
    ofertas = estado.get('ofertas_recibidas') or []
    if not ofertas:
        return _ayuda_mercado() + [
            (O.R_VACIO, "Sin ofertas", "Cuando un club quiera a uno de los tuyos, sonará aquí. PONER EN VENTA abre tu plantilla."),
            (O.R_COTIZADOS, "Tus joyas", "Tus jugadores más caros. Clic: su ficha."),
            (O.R_VOLVER, "Volver", "Regresa al hub (también ESC o Enter)."),
        ]
    if estado.get('contra_abierta'):
        return [
            (O.R_PANEL, "Contraoferta", "Pide más por el jugador. Responden por correo en 1 a 3 días (el último día, a las 3 horas)."),   # v0.4.26.0
            (O.R_MONTO, "Monto", "Escribe la cifra con los números; Retroceso borra el último dígito."),
            (_union([O.R_MAS5, O.R_MAS10, O.R_MAS25]), "+5% +10% +25%", "Sube el monto sobre la oferta original."),
            (O.R_ENVIAR, "Enviar", "Envía la contraoferta (también Enter). ESC la cancela."),
        ]
    n = min(len(ofertas), O.MAX_VISIBLES)
    return _ayuda_mercado() + [
        (_union(O.rect_oferta(i) for i in range(n)), "Ofertas", "Cuánto frente a su valor, qué pierde tu once y cuándo vence. Clic o ↑ ↓ para elegir."),
        (O.R_FICHA, "Por quién llaman", "Tu jugador. Clic o tecla V: su ficha completa."),
        (O.R_CLUB, "Quién llama", "El club que lo quiere y desde dónde."),
        (O.R_TRATO, "El trato", "Cuánto ponen frente a lo que vale, cuánto te queda a ti y quién entraría en su sitio."),
        (O.R_ACEPTAR, "Aceptar", "Vende al jugador por el monto ofrecido (tecla A)."),
        (O.R_RECHAZAR, "Rechazar", "Rechaza la oferta y el jugador se queda (tecla R)."),
        (O.R_CONTRA, "Contraofertar", "Abre el panel para pedir más dinero al club comprador (tecla C)."),
        (O.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
    ]


AYUDA['ofertas_screen'] = _ayuda_ofertas


# ---------------------------------------------------------------- estadísticas
def _ayuda_stats(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import stats_screen as S
    return [
        (_union([S.R_ALCANCE_LIGA, S.R_ALCANCE_MI]), "Alcance", "Toda la liga o solo tu equipo (teclas L y T)."),
        (_union(S.rect_tab(i) for i in range(len(S.TABS))), "Pestañas",
         "Goleadores, asistencias, vallas invictas y mejores notas (Tab)."),
        (S.R_ELEGIDO, "El elegido", "Su cifra, a cuánto está del primero y cómo va en lo demás. Clic abre su ficha."),
        (S.R_TABLA, "La lista", "↑ ↓ o rueda; clic, Enter o V abre la ficha. En negro, los tuyos. La barra se mide contra el primero."),
        (S.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
    ]


AYUDA['stats_screen'] = _ayuda_stats


# ---------------------------------------------------------------- guardar partida
def _ayuda_guardar(estado: dict) -> list:
    from alpha_football.ui import save_slots_screen as G
    return [
        (_union(G.rect_slot(i) for i in range(5)), "Slots", "Clic o ↑ ↓ y Enter para guardar ahí. Supr borra el slot elegido."),
        (G.R_DETALLES, "Detalles", "Club, DT, temporada, puesto, caja y últimos cinco partidos de cada partida guardada."),
        (G.R_VOLVER, "Volver", "Regresa sin guardar (también ESC)."),
        (G.R_SALIR, "Salir al menú", "Deja la partida y vuelve al menú principal (sin guardar)."),
    ]


AYUDA['save_slots_screen'] = _ayuda_guardar


# ---------------------------------------------------------------- resumen de temporada
def _ayuda_resumen(estado: dict) -> list:
    from alpha_football.ui import resumen_temporada_screen as T
    return [
        (T.R_BANNER, "Campeón", "El campeón de la liga, con su figura, y tu puesto final."),
        (T.R_CLASIFICACION, "Clasificación final", "Tabla final de tu liga, con tu club en tinta."),
        (T.R_PREMIOS, "Premios", "Bota de oro, máximo asistente, guante de oro y MVP de la liga."),
        (T.R_BONO, "Bono", "Dinero que recibe el club por la posición en la liga y lo cobrado en la copa."),
        (T.R_AVANZAR, "Empezar temporada", "Cierra la temporada y arranca la siguiente (Enter o Espacio)."),
    ]


AYUDA['resumen_temporada_screen'] = _ayuda_resumen


# ---------------------------------------------------------------- editor (equipo / jugador / lista abierta)
def _ayuda_editor(estado: dict) -> list:
    from alpha_football.ui import edit_screen as E
    drop = estado.get('edit_dropdown_activo')
    if drop:
        ops = E._opciones_dropdown(drop, estado)
        nombre = {'estilo_dt': "estilo táctico", 'posicion': "posición", 'rasgo': "rasgo"}.get(
            drop, "opción" if str(drop).startswith('ed:') else "rubro" if '_rubro_' in str(drop) else "patrocinador")
        its_drop = []
        if ops:
            its_drop.append((_union(r for _v, _t, r in ops), "Lista desplegada", f"Clic en un {nombre} para elegirlo."))
        its_drop += [
            (E.R_FORMULARIO, "Ficha", "Un clic fuera de la lista la cierra sin cambiar nada."),
            (E.R_APLICAR, "Guardar", "Guarda la base editada para las próximas carreras."),
        ]
        return its_drop
    seccion = estado.get('edit_seccion', 'clubes')
    its = [(_union(E.rect_seccion(i) for i in range(len(E.SECCIONES))), "Secciones",
            "Clubes, jugadores, DT, ligas y copas, marcas o reglas (Tab).")]
    if seccion == 'ligas':
        its += [(E.R_COL_LISTAS, "Ligas y copas", "Primeras divisiones, copas y segundas. Busca o usa ↑ ↓."),
                (E.R_SUBTABS, "Páginas de la ficha", "Cambia entre nombre y reglas económicas (RePág / AvPág)."),
                (E.R_NOMBRE_LIGA, "Nombre", "Clic y escribe. Vacío vuelve al nombre de fábrica.")]
    elif seccion == 'marcas':
        its += [(_union(E.rect_tab_liga(i) for i in range(len(E.REGIONES))), "Región", "Filtra las marcas por región."),
                (E.R_COL_LISTAS, "Marcas", "Busca por nombre y elige una marca de la lista."),
                (E.R_NOMBRE_MARCA, "Nombre", "Clic y escribe el nuevo nombre de la marca.")]
    elif seccion == 'reglas':
        its += [(E.R_COL_LISTAS, "Reglas del juego", "Las reglas valen para todas tus partidas, también las empezadas."),
                (E.R_CONTENIDO, "Reglas", "Ajusta consejos, pizarra, mantenimiento, último baile y camisetas.")]
    else:
        its.append((_union(E.rect_tab_liga(i) for i in range(len(E.pestanas_editor()))), "País y copa",
                    "País o copa que se edita; abajo, 1ª o 2ª división."))
        its.append((E.R_COL_LISTAS, "Lista y buscador",
                    "Filtra por nombre y muestra cuántos cambios tiene cada club."))
        its.append((E.R_SUBTABS, "Páginas de la ficha",
                    "Pasa entre páginas con clic, RePág/AvPág, [ ] o LT/RT."))
        if seccion == 'clubes':
            its += [(E.R_CONTENIDO, "Ficha del club",
                     "Lo editado va en negrita con marca roja; el botón de reinicio devuelve un campo."),
                    (E.R_NUEVO, "Club nuevo", "Entra en lugar del elegido: la liga sigue con 12 clubes.")]
        else:
            pag_actual = (estado.get('edit_paginas') or {}).get('dts' if seccion == 'entrenadores' else 'jugadores')
            its.append((E.R_LIBRES, "Sin club", "Los DT o jugadores que no tienen club."))
            if pag_actual == 'fama':
                its += [(pygame.Rect(592, 198, 268, 392), "Estatus",
                         "Muestra cómo arranca con lo editado: fama, cariño, camisetas o trato en prensa."),
                        (pygame.Rect(872, 198, 380, 394), "Campos de estatus",
                         "Edita historia, nivel de líder, cariño, cantera o pasado del técnico; cada campo se devuelve con un clic.")]
            else:
                its += [(E.R_CONTENIDO, "Ficha y vista previa",
                         "Edita campos y mira el cambio en vivo; cada campo se devuelve con un clic."),
                        (E.R_FORMULARIO, "Estatus",
                         "En la página Estatus defines fama, liderazgo y cariño, y ves cómo arranca en carrera.")]
            if seccion == 'jugadores':
                its.append((E.R_NUEVO, "Nuevo jugador", "Crea uno en el club elegido o sin club."))
    its += [(E.R_RESET_PAG, "Volver página a fábrica",
             "Devuelve todos los campos de esta página a lo original (con aviso)."),
            (E.R_APLICAR, "Guardar", "Guarda para las próximas carreras (Ctrl+S). Deja 3 copias."),
            (E.R_DESHACER, "Deshacer", "Vuelve un paso atrás (Ctrl+Z)."),
            (E.R_VOLVER, "Volver", "Si hay cambios sin guardar, pregunta antes (Esc)."),
            (E.R_RESTAURAR, "Restaurar base", "Pide confirmación y deja una copia .bak con la fecha."),
            (_union([E.R_ARCHIVO, E.R_IMPORTAR]), "Archivo", "Exporta o importa la base en un JSON.")]
    return its


AYUDA['edit_screen'] = _ayuda_editor


# ---------------------------------------------------------------- ascensos y descensos
def _ayuda_promo(estado: dict) -> list:
    from alpha_football.ui import promo_releg_screen as P
    r = P.rects_promo()
    return [
        (r['cabecera'], "Tu resultado", "Si tu club subió, bajó o se mantiene, y el premio o castigo de media."),
        (_union([r['ascienden'], r['descienden']]), "Tu país", "Clubes que suben a 1ª y bajan a 2ª en tu país."),
        (r['paises'], "Todas las ligas", "Ascensos y descensos del resto de los países."),
        (r['retiros'], "Retiros", "Jugadores que se retiran (los de tu club primero) y el juvenil que los reemplaza."),
        (r['continuar'], "Continuar", "Sigue a la nueva temporada (Enter o ESC)."),
    ]


AYUDA['promo_releg_screen'] = _ayuda_promo


def _copas(union: str) -> str:
    """"Champions, Libertadores o Intercontinental", con los nombres del editor."""
    ultima = nombre_copa('intercontinental')
    ultima = "Intercontinental" if ultima == COPAS_DEFECTO['intercontinental'] else ultima
    return f"{nombre_copa('champions')}, {nombre_copa('libertadores')} {union} {ultima}"


# ---------------------------------------------------------------- otras ligas (ligas / copas)
def _ayuda_otras_ligas(estado: dict) -> list:
    from alpha_football.ui import otras_ligas_screen as O
    if estado.get('otras_ligas_copas'):
        return [
            (O.rect_tab_copas(), "Ver ligas", "Vuelve a las tablas de las ligas (tecla C)."),
            (_union([O.rect_copa(0), O.rect_copa(1), O.rect_copa(2)]), "Copas", f"{_copas('o')}; ← → cambian. Cada una dice cómo va."),
            (O.R_COPA, "Copa elegida", "Negro pasa, gris al playoff. En las llaves gana la tinta. En la última, la gran final y su palmarés."),
            (O.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
        ]
    from alpha_football.paises import TIPOS_LIGA
    n = len(TIPOS_LIGA)
    return [
        (O.rect_tab_copas(), "Copas", f"Muestra cómo van {_copas('e')} (tecla C)."),
        (_union([O.rect_division(0), O.rect_division(1)]), "División", "1ª o 2ª división del país elegido (← →)."),
        (_union(O.rect_pais(i) for i in range(n)), "Países", "Clic o ↑ ↓ para ver la liga de otro país."),
        (O.R_PANEL, "Tabla", "Negro: va a copa o sube. Rojo: baja. La flecha compara con la jornada pasada. G, E y P: los últimos 5."),
        (O.R_LIDER, "Líder", "El primero con su figura y su ventaja; al terminar la liga, el campeón."),
        (O.R_GOLEADORES, "Goleador", "Los tres que más goles llevan en esa liga."),
        (O.R_RESULTADOS, "Jornada", "Los marcadores de la última jornada jugada."),
        (O.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
    ]


AYUDA['otras_ligas_screen'] = _ayuda_otras_ligas


# ---------------------------------------------------------------- plantilla
def _ayuda_capitan(estado: dict) -> list:
    """La ventana de la cinta, encima de Dirección o de Plantilla."""
    from alpha_football.ui import capitan_ventana as V
    n = len(V.lista(estado))
    return [(_union(V.rect_carta(i, n) for i in range(n)), "Candidatos",
             "De «Con voz» a «Líder ALPHA». Cuentan cómo llegó, el carácter, la edad y los partidos con la cinta."),
            (R(V.R_VENTANA.x + 18, V.R_CERRAR.y - 142, V.R_VENTANA.width - 36, 134), "Qué cambia",
             "Lo que da según su rango y a quién le mueve la moral. Si queda corto para el club, el plantel se desanima."),
            (V.R_CONFIRMAR, "Darle la cinta", "Lo nombra capitán (Enter)."), (V.R_CERRAR, "Cerrar", "Todo queda como estaba (Esc).")]


def _ayuda_plantilla(estado: dict) -> list:
    from alpha_football.ui import entrenamiento_screen as T, ficha_jugador as FJ, plantilla_screen as P
    r = P._rects()
    if estado.get('capitan_ventana') is not None:
        return _ayuda_capitan(estado)
    if estado.get('plantilla_liberar_sel') is not None:       # v0.4.27.0: la ventana de confirmar LIBERAR
        rs = P.rects_overlay_liberar()
        return [(P.R_OVERLAY_LIB, "Liberar jugador",
                 "Queda como agente libre y pagas esta indemnización (la mitad de los sueldos pendientes)."),
                (rs['confirmar'], "Confirmar", "Libera al jugador y paga la indemnización (Enter)."),
                (rs['cancelar'], "Cancelar", "Cierra la ventana sin liberar a nadie (Esc).")]
    if estado.get('plantilla_dorsal') is not None:
        return [(R(P.R_DORSAL.x + 296, P.R_DORSAL.y + 64, 704, 414), "Los 99 números",
                 "En rojo, el suyo; en gris, los que ya tienen dueño: si eliges uno de esos, los dos cambian."),
                (P.rect_cerrar_dorsal(), "Cancelar", "Cierra sin cambiar nada (Esc).")]
    if estado.get('plantilla_ficha'):
        return _ayuda_ficha_grande(FJ, 7)
    if isinstance(estado.get('plantilla_ficha_ext'), tuple):
        return _ayuda_ficha_grande(FJ, 1)
    if T.ventana_abierta(estado):
        objetivos, rs = T.rects_objetivos(), T.rects_ventana()
        return [(_union(T.rect_fila_curso(i) for i in range(T.FILAS_CURSO)), "1. Alumno",
                 "Clic o ↑ ↓. Arriba, los que más pueden crecer. Los números son su media y su techo."),
                (_union(objetivos.values()), "2. Qué aprende",
                 "Un atributo (+3), un puesto (pasa a rendir 97 %) o un rasgo. En gris, lo que no puede aprender."),
                (rs['confirmar'], "3. Confirmar", "Empieza el curso: 90 días, y un puesto nuevo de 45 a 150 según lo cerca que esté del suyo. Si ya tenía otro, lo cambia y arranca de cero."),
                (rs['cancelar'], "Cancelar", "Cierra sin cambiar nada (Esc).")]
    tab = estado.get('plantilla_tab') or 'jugadores'
    pestanas = (_union(P.rects_pestanas().values()), "Pestañas",
                "Jugadores, entrenamiento, contratos y préstamos (Tab).")
    if P._de_finanzas(estado, estado.get('plantilla_tab') or 'jugadores'):
        pestanas = _pestanas_finanzas()
    volver = (r['volver'], "Volver", "Regresa al hub (también ESC).")
    if tab == 'entrenamiento':
        return [
            pestanas,
            (_union(T.rect_semana(i) for i in range(3)), "Semanas listas",
             "Teclas 1, 2 y 3. Más cuadritos = más crecen, más se cansan y más se lesionan."),
            (_union(T.rect_dia(i) for i in range(7)), "Día por día",
             "Clic o Enter: suave, fuerte, descanso. Se repite cada semana; los días de partido no se tocan."),
            (T.R_BALANCE, "Impacto y plantel",
             "Media al mes, energía, riesgo, quién mejora y quién está fundido. Clic en una cara abre su ficha."),
            (T.R_ENFOQUE, "Enfoque por línea", "Cada 60 días un punto pasa a ese atributo; la media no cambia."),
            (T.R_CURSOS, "Cursos especiales",
             "Hasta 3 alumnos a la vez (45 a 150 días). Clic en un alumno abre su ficha; QUITAR pide confirmar."),
            volver]
    if tab == 'contratos':
        c = P._rects_contratos()
        return [
            pestanas,
            (P.R_LISTA, "Contratos",
             "Arriba, los que vencen antes. Sueldo contra lo que piden; clic en la cara o Enter abre la ficha."),
            (R(P.R_FICHA.x, P.R_FICHA.y, P.R_FICHA.width, c['renovar'].y - P.R_FICHA.y - 6), "Nómina y detalle",
             "Sueldos al año contra el tope, cara del elegido y su sueldo frente a lo que pide para renovar."),
            (c['renovar'], "Renovar contrato", "Abre la negociación para extender su contrato (tecla R o botón en la fila)."),
            (c['transferible'], "Vender", "Lo pone en venta (o lo quita) sin salir de aquí (tecla T)."),
            (c['ficha'], "Ver ficha", "La ficha completa del jugador (Enter, V o clic en su foto)."),
            (P.R_COMPARAR, "Comparar", "El elegido contra otro de tu plantilla o de favoritos, lado a lado (tecla X)."),
            (c['liberar'], "Liberar jugador", "Queda libre y pagas la mitad de sus sueldos pendientes (tecla L; antes confirmas)."),
            volver]
    if tab == 'prestamos':
        return [
            pestanas,
            (P.R_LISTA, "Préstamos", "Los que tienes a préstamo, los tuyos cedidos y los acordados que esperan el mercado."),
            (_union(b for _f, b in P.rects_prestamos(P.FILAS_PR)), "Concluir / cancelar",
             "CONCLUIR devuelve al jugador a su club (ya, o al abrir el mercado). CANCELAR anula un acuerdo pendiente."),
            (R(P.R_FICHA.x, P.R_FICHA.y, P.R_FICHA.width, P.rect_ceder().y - P.R_FICHA.y - 6), "En la vitrina",
             "Los tuyos en la lista de préstamo: los clubes te mandan ofertas de cesión."),
            (P.rect_ceder(), "Elegir a otro", "Va a Jugadores para poner a alguien en la lista (tecla P)."),
            volver]
    ficha = R(P.R_FICHA.x, P.R_FICHA.y, P.R_FICHA.width, r['ficha'].y - P.R_FICHA.y - 6)
    cab = _union(P.rect_columna(c) for c, _t, _x in P.COLUMNAS)
    return [
        pestanas,
        (_union(P.rects_filtros().values()), "Filtro por línea", "Todos, porteros, defensas, medios o delanteros (tecla F)."),
        (r['orden'], "Orden rápido", "Cicla el orden: puesto, media, edad, valor y contrato (tecla S)."),
        (cab, "Encabezados", "Clic en una columna para ordenar por ella; otro clic invierte (flecha ▲ ▼)."),
        (R(P.R_LISTA.x + 3, P.FILA_Y0, P.R_LISTA.width - 6, P.FILAS_VISIBLES * P.FILA_H), "Jugadores",
         "Clic o ↑ ↓ para elegir; Enter abre su ficha. En negrita, tu once. Debajo: lesión, sanción, venta, curso..."),
        (ficha, "Ficha", "Estado, media, potencial, valor, contrato, atributos y temporada del jugador elegido."),
        (ficha, "Forma", "De PÉSIMA a IMPARABLE (últimas 5 notas); multiplica de ×0.5 a ×2 lo que suben media y potencial."),
        # v0.4.26.0: forma, energía y moral (misma ficha)
        (ficha, "Forma imparable",
         "3 notas seguidas de 7.7+; dura 5 partidos (progresa ×2) y baja a buena. Moral 85+: +25 % (tope ×3)."),
        (ficha, "Energía", "Recupera ≈ 41-51 por semana (según resistencia); un partido gasta ~40. Cada 3-4 días, rota."),
        (ficha, "Moral", "Ganar tras 3 sin ganar sube +10 a toda la plantilla; un título, +25; pasar de fase en copa, +8."),
        (r['ficha'], "Ver ficha", "La ficha grande: dónde rinde, atributos, contrato y todas sus acciones (Enter o V)."),
        (P.R_COMPARAR, "Comparar", "El elegido contra otro de tu plantilla o de favoritos, lado a lado (tecla X)."),
        (r['curso'], "Curso especial", "Lo manda a aprender un atributo, un puesto o un rasgo (tecla C)."),
        (r['renovar'], "Renovar contrato", "Abre la negociación para extender su contrato (tecla R)."),
        (r['transferible'], "Transferible", "Lo pone en venta o lo quita (tecla T). Ponerlo baja su moral."),
        (r['dorsal'], "Dorsal", "Cambia su número (tecla N, o clic en el número de la lista)."),
        (P.R_LISTA, "Capitán", "La «C» es del que lleva la cinta. Para dársela a otro: tecla B, o HACER CAPITÁN en su ficha."),
        (r['lista_prestamo'], "Préstamo", "Pone al jugador en la lista de préstamo: los clubes te mandan ofertas de cesión (tecla P)."),
        (r['liberar'], "Liberar jugador", "Queda libre y pagas la mitad de sus sueldos pendientes (tecla L; antes ves el monto y confirmas)."),
        volver,
    ]


def _ayuda_ficha_grande(FJ, n: int) -> list:
    """La ficha grande abierta encima de una pantalla, con `n` botones al pie."""
    g, pie = FJ.R_GRANDE, FJ.rects_acciones(n)
    alto = pie[0].y - g.y - 64
    return [(R(g.x + 14, g.y + 58, 300, alto), "Quién es", "Su dibujo con el dorsal, media, potencial, forma y valor."),
            (R(g.x + 326, g.y + 58, 452, alto), "Qué sabe hacer", "Atributos, su temporada, lo famoso que es, cuánto lo quieren, las camisetas que vende, rasgo y carácter."),
            (R(g.x + 792, g.y + 58, 414, alto), "Dónde rinde",
             "Negro: su puesto. Blanco: también lo juega. Amarillo cumple, naranja sufre, rojo ni lo intentes."),
            (_union(pie), "Acciones", "Lo que puedes hacer con él. Esc o un clic fuera cierra la ficha."),
            (FJ.R_COMPARAR, "Comparar", "Lo pone al lado de otro de tu plantilla o de favoritos (tecla X)."),
            (FJ.R_HINCHADA, "Hinchada", "Las camisetas más vendidas y los más queridos de su club, y los del mundo (tecla Z).")]


AYUDA['plantilla_screen'] = _ayuda_plantilla


# ---------------------------------------------------------------- lo común de Negociaciones
def _ayuda_mercado() -> list:
    from alpha_football.ui import mercado_comun as MC
    return [
        (_union(MC.rects_pestanas().values()), "Pestañas",
         "Pasa de una sección a otra sin volver al menú: clic o Tab."),
        (MC.R_ESTADO, "Tu mercado", "Presupuesto, plazas de plantilla y cuánto le queda a la ventana de pases."),
    ]


def _ayuda_ficha_mercado(estado: dict) -> list:
    """La ficha de un jugador abierta sobre Ofertas, Historial, Ojeador, la mesa o una propuesta de Favoritos."""
    from alpha_football.ui import ficha_jugador as FJ, mercado_comun as MC
    return _ayuda_ficha_grande(FJ, len(MC._acciones(estado, estado['ficha_mercado'][0])))


# ---------------------------------------------------------------- buscador (normal / filtros abiertos)
def _ayuda_buscador(estado: dict) -> list:
    from alpha_football.ui import buscador_screen as B
    if estado.get('filtros_abierto'):
        campos = [B.rect_campo(c) for c in B.CAMPOS]
        pasos = [B._rect_paso(c, s) for c in B.CAMPOS for s in (-1, 1)]
        return [
            (_union(campos + pasos), "Rangos", "Mínimo y máximo de edad, media, potencial y precio. Escribe (Tab = siguiente) o usa - / +."),
            (_union([B.R_POS_F, B.R_LIGA_F]), "Posición y liga", "POS abre los puestos exactos y las líneas; la liga cambia con cada clic."),
            (B.R_LIMPIAR, "Limpiar", "Vuelve todos los rangos a sus valores por defecto."),
            (B.R_APLICAR, "Aplicar", "Aplica los filtros y busca (Enter). ESC o clic fuera cierra sin aplicar."),
        ]
    if estado.get('ficha_mercado'):
        from alpha_football.ui import ficha_jugador as FJ
        return _ayuda_ficha_grande(FJ, 4)
    r = B._rects()
    return _ayuda_mercado() + [
        (r['nombre'], "Nombre", "Clic y escribe parte del nombre; Enter busca. Mientras escribes, H es una letra."),
        (_union([r['pos'], r['liga']]), "Posición y liga", "POS abre los puestos exactos y las líneas; la liga cambia con cada clic."),
        (_union([r['buscar'], r['limpiar']]), "Buscar / limpiar", "BUSCAR aplica los filtros; LIMPIAR los borra todos."),
        (B.R_FILTROS, "Filtros", "Abre los rangos de edad, media, potencial y precio."),
        (B.R_SOLO_LIBRES, "Solo agentes libres", "Muestra solo jugadores sin club (se fichan sin pagar traspaso)."),
        (B.R_EN_OFERTA, "En oferta", "Filtra jugadores rebajados por clubes en apuros y remates, ordenados por media."),
        (R(24, B.Y_FICHAS, 540, 28), "Notas", "Cada filtro puesto es una nota amarilla: un clic y se quita."),
        (_union(v for k, v in r.items() if k.startswith('orden_')), "Ordenar",
         "Clic en el título de la columna para ordenar; otro clic invierte."),
        (B.R_LISTA, "Resultados", "Los que cumplen los filtros. Clic o ↑ ↓ para elegir; otro clic abre su ficha."),
        (R(B.R_FICHA.x, B.R_FICHA.y, B.R_FICHA.width, r['favorito'].y - B.R_FICHA.y - 6), "Expediente", "Su precio contra tu caja, el sueldo que pide y el cara a cara con tu titular. V: la ficha completa."),
        (r['favorito'], "Favorito", "Agrega o quita al jugador de tu lista de FAVORITOS (en NEGOCIACIONES)."),
        (r['fichar'], "Negociar fichaje", "Abre la negociación con su club y luego con el jugador."),
        (r['prestamo'], "Préstamo", "Pide al jugador a préstamo por 6 meses o 1 año pagando un % del sueldo."),
        (r['volver'], "Volver", "Regresa al hub (también ESC)."),
    ]


AYUDA['buscador_screen'] = _ayuda_buscador


# ---------------------------------------------------------------- favoritos
def _ayuda_favoritos(estado: dict) -> list:
    from alpha_football.ui import favoritos_screen as FV
    if isinstance(estado.get('ficha_mercado'), tuple):
        return _ayuda_ficha_mercado(estado)
    if estado.get('ficha_mercado'):
        from alpha_football.ui import ficha_jugador as FJ
        return _ayuda_ficha_grande(FJ, 4)
    r = FV._rects()
    if not FV.N._favs(estado):
        return _ayuda_mercado() + [
            (_union(FV.rect_mirar(x, True) for x in FV.rects_propuestas()), "Te convienen", "Tres propuestas que puedes pagar. Clic en la foto: su ficha."),
            (_union(FV.rects_seguir()), "Seguir", "Lo agrega a favoritos para vigilar precio, media y club."),
            (FV.R_IR, "Negociar", "Va al buscador de jugadores."),
            (FV.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
        ]
    return _ayuda_mercado() + [
        (FV.R_NOMBRE, "Buscar", "Clic y escribe parte del nombre para filtrar tus favoritos."),
        (FV.R_LISTA, "Favoritos", "Cada tarjeta dice qué cambió desde que lo sigues: media, precio y club. Otro clic en el elegido: su ficha."),
        (r['prestamo'], "Préstamo", "Pídelo por 6 meses o 1 año pagando parte de su sueldo."),
        (r['ficha'], "Ficha", "Todo sobre él: atributos, puestos y contrato (tecla V)."),
        (r['favorito'], "Quitar", "Lo saca de tu lista de favoritos (tecla Supr)."),
        (r['fichar'], "Negociar fichaje", "Abre la negociación con su club y luego con el jugador (Enter)."),
        (FV.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
    ]


AYUDA['favoritos_screen'] = _ayuda_favoritos


def _ayuda_mira(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import mira_screen as MI
    its = _ayuda_mercado() + [(_union(MI.rects_secciones().values()), "Secciones", "Todo junto, favoritos, recibidas, enviadas, concretadas y caídas. Teclas 1 a 6.")]
    filas = MI._datos(estado)[estado.get('mira_sec') if estado.get('mira_sec') in MI.VACIOS else 'todo']
    if filas:
        its += [(MI.R_LISTA, "Los tratos", "Rojo: te toca. Negro: lo están pensando. ↑ ↓ o clic elige; otro clic abre su ficha."),
                (MI.R_FICHA, "El elegido", "Lo último que se dijo y qué puedes hacer. CONTINUAR sigue la negociación donde la dejaste.")]
    else:
        its.append((MI.R_BUSCAR, "Empezar", "Te lleva a buscar jugadores o a poner en venta a los tuyos."))
    return its + [(MI.R_VOLVER, "Volver", "Regresa al hub (también ESC).")]


AYUDA['mira_screen'] = _ayuda_mira


# ---------------------------------------------------------------- historial de pases
def _ayuda_historial_pases(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import historial_pases_screen as H
    r = H._rects()
    return _ayuda_mercado() + [
        (_union([r['general'], r['propio']]), "General / propio", "Todos los pases o solo los de tu club (← →)."),
        (_union([r['club'], r['liga'], r['ventana'], r['limpiar']]), "Filtros",
         "Por club (clic y escribe), liga y ventana de pases."),
        (_union(H.R_CARAS), "Los más caros", "Los tres pases más caros de lo que estás viendo. Clic: la ficha del jugador."),
        (H.R_NETO, "Tu balance", "Lo que gastaste contra lo que cobraste en la ventana elegida."),
        (H.R_LISTA, "Pases", "Clic en un título ordena (otro invierte). ↑ ↓ o RePág/AvPág eligen; Enter, V u otro clic abren la ficha."),
        (r['volver'], "Volver", "Regresa al hub (también ESC)."),
    ]


# ---------------------------------------------------------------- cantera (v4.8.0)
def _ayuda_cantera(estado: dict) -> list:
    from alpha_football.ui import cantera_screen as CS, ficha_jugador as FJ
    if isinstance(estado.get('cantera_ficha'), tuple):
        return _ayuda_ficha_grande(FJ, 1)
    r, tab = CS._rects(), estado.get('cantera_tab', 'chicos')
    volver = (r['volver'], "Volver", "Regresa al hub (también ESC).")
    pestanas = (_union([CS.rect_pestana(i) for i in range(4)]), "Pestañas", "Clic o Tab: chicos, equipo juvenil, captación y los que ya salieron.")
    if tab == 'equipo':
        return [pestanas, (pygame.Rect(24, 104, 600, 592), "Liga Juvenil", "Juega sola, 14 fechas por temporada. Los minutos y las notas mueven el desarrollo."),
                (pygame.Rect(634, 360, 622, 336), "Copa de los Pelados", "A mitad de temporada. Tu último partido se ve en viñetas con V."), volver]
    if tab == 'captacion':
        return [pestanas, (pygame.Rect(24, 104, 1232, 466), "Captación", "Una salida por temporada: eliges zona y puesto, llegan seis a los 21 días y te quedas con uno o dos."),
                (pygame.Rect(24, 580, 1232, 60), "Puesto y envío", "El resultado es incierto: el ojeador acierta más con mejores Ojeadores en la ciudad deportiva."), volver]
    if tab == 'casa':
        return [pestanas, (pygame.Rect(24, 104, 792, 592), "Los que salieron", "Dónde andan y cómo les va. ↑ ↓ para recorrerlos; Enter abre su ficha si sigue activo."),
                (pygame.Rect(826, 104, 430, 592), "Su historia", "Con V vuelves a ver el debut, si ya debutó; clic en la escena abre su ficha."), volver]
    return [
        pestanas,
        (CS.R_LISTA, "Canteranos", "Cada 6 meses llegan nuevos y aquí caen los relevos de retirados. Clic en foto o V abre su ficha."),
        (CS.R_FICHA, "Ficha", "Quién es, relevo si aplica, evolución y qué tanto se sabe de su techo (franja de la gráfica)."),
        (r['subir'], "Subir", "Lo pasa al primer equipo con contrato nuevo (tecla S). Necesita cupo en la plantilla."),
        (r['plan'], "Plan y mentor", "En qué trabaja y qué veterano lo apadrina, hasta 3 parejas (tecla P). Un mal ejemplo le quita."),
        (r['prestar'], "Prestar", "Firma y se va cedido al club que elijas (tecla T)."),
        (r['contrato'], "Contrato", "Hasta 3 contratos juveniles: es más difícil que se vaya en una renovación (tecla C)."),
        (r['liberar'], "Liberar", "Lo saca de la cantera; pide confirmación (tecla L, Enter confirma)."),
        volver,
    ]


# ---------------------------------------------------------------- ciudad deportiva
def _ayuda_ciudad(estado: dict) -> list:
    from alpha_football.ui import ciudad_screen as CS
    r = CS._rects()
    if estado.get('ciudad_zona'):
        vista = [(r['pano'], "La zona", "El dron da la vuelta. Flechas: vuela a la vecina. Clic en otro edificio va allá; en el suelo, sube."),
                 (r['subir'], "Volver al aire", "Sube a ver toda la ciudad (también ESC).")]
        if CS.hay_fantasma(estado):
            vista.append((r['fantasma'], "Nivel siguiente", "Prende o apaga el contorno punteado de lo que se construiría (N)."))
    else:
        vista = [(r['pano'], "La ciudad", "Clic o Enter baja a la zona. Cuadritos: nivel, de 1 a 5. Estrella: hay especialidad por elegir.")]
    return vista + [
        (r['ficha'], "Ficha", "Lo que da hoy, lo que dará, cuánto cuesta y cuántos días tarda. Máximo dos obras a la vez."),
        (r['rama'], "Especialidad", "En los niveles 3 y 5 se elige una de dos ramas (X). Cambiarla cuesta."),
        (r['encargado'], "Encargado", "Tres candidatos con virtudes y mañas (E). Cobra sueldo; sin él todo sigue igual."),
        (r['construir'], "Construir", "C, o Enter estando abajo; pide confirmación. Luego cada nivel nuevo cobra mantenimiento."),
        (r['volver'], "Volver", "Regresa al hub (también ESC)."),
    ] + ([(r['ver'], "Ver estadio", "El estadio en 3D con su nombre y sus cinco niveles (V).")]
         if estado.get('ciudad_sel', 'estadio') == 'estadio' else [])


def _ayuda_estadio(estado: dict) -> list:
    from alpha_football import estadios
    from alpha_football.ui import estadio_screen as ES, manga as M
    v = estado.get('estadio_ver') or {}
    its = [(ES.R_ESTADIO, "El estadio", "Arrástralo con el ratón o usa ← → para girarlo."),
           (ES.R_LETRERO, "El letrero", "La marca va por contrato. En tu club, Enter o R cambia el nombre; ESC cancela."),
           (_union([ES.rect_nivel(n) for n in range(1, ES.NIVELES + 1)]), "Los cinco niveles",
            "Así quedaría el estadio en cada nivel. Teclas 1 a 5 o clic.")]
    if v and estadios.puede_renombrar(estado, v.get('equipo')) and ES._puede_original(estado, v['equipo']):
        its.append((ES.R_ORIGINAL, "Volver al original", "Recupera el nombre de fábrica."))
    if v and ES._hay_construir(estado, v):
        its.append((ES.R_CONSTRUIR, "Construir", "Lleva a la ciudad deportiva con el estadio elegido."))
    return its + [(pygame.Rect(M.R_VOLVER), "Volver", "Regresa a donde estabas (también ESC).")]


# ---------------------------------------------------------------- el tamaño del club
def _ayuda_crecimiento(estado: dict) -> list:
    from alpha_football.ui import crecimiento_screen as CS
    vistas = (_union([r for _c, _t, r in CS.rects_vistas()]), "Vistas", "Los pilares, la historia del club y los clubes de tu liga (Tab o 1 2 3).")
    volver = (pygame.Rect(manga.R_VOLVER), "Volver", "Regresa al hub (también ESC).")
    if estado.get('crece_vista') == 'historia':
        return [vistas, (CS.R_TORRES, "Las temporadas", "Una torre por temporada cerrada; la punteada es la de hoy. Triángulo: cambió de escalón. ← → elige."),
                (CS.R_LADO, "Qué pasó", "De dónde a dónde fue el club, cómo cerró cada pilar y lo que más pesó."), volver]
    if estado.get('crece_vista') == 'liga':
        return [vistas, (CS.R_ESCENA, "Tu liga", "Los clubes del más grande al más chico. Cada tramo de la barra es un escalón. ↑ ↓ elige."),
                (CS.R_LADO, "El club elegido", "Su escalón, cuánto te lleva o le llevas y si ha crecido en tu carrera."), volver]
    return [vistas,
            (pygame.Rect(CS.X_PILARES, CS.R_ESCENA.y + 6, CS.PASO * 5, CS.Y_LOSA - CS.R_ESCENA.y + 18), "Tu escalón",
             "El escudo está en el escalón de hoy. Si sale otro más pálido, ahí quedaría si la temporada cerrara ya."),
            (CS.R_REGLA, "Los cinco escalones", "Cada uno son 20 puntos. Línea blanca: tu tamaño. Punteada: el que llevas."),
            (_union([CS.rect_pilar(i) for i in range(5)]), "Los pilares",
             "Más valor, más alta la columna. La agrietada es la floja: el club no pasa de un escalón sobre ella."),
            (CS.R_RESUMEN, "Cómo va", "El tamaño con el que juegas, el que llevas y qué falta. El escalón solo cambia al cerrar la temporada."),
            (CS.R_PILAR, "El pilar elegido", "Qué da, qué lo movió esta temporada y cómo subirlo."),
            (CS.R_IR, "Mejorarlo", "Te lleva a la pantalla donde se arregla (Enter sobre el pilar)."), volver]


# ---------------------------------------------------------------- calendario (v0.4.11.0)
def _ayuda_calendario(estado: dict) -> list:
    from alpha_football.ui import calendario_screen as KS
    r = KS._rects()
    return [
        (KS.R_PROXIMO, "Próximo partido", "Tu siguiente cruce con escudos, estadio y botón para simular hasta ese día."),
        (KS.R_CAMINO, "Camino de la temporada", "Resultados recientes y próximos cruces. Clic en uno salta a su mes."),
        (KS.R_GRILLA, "Mes", "Clic en un día futuro simula hasta ahí. Franja verde: mercado abierto; rojo: cierre; marco doble: hoy."),
        (r['prev'], "Mes anterior", "También con la flecha izquierda."),
        (r['next'], "Mes siguiente", "También con la flecha derecha."),
        (r['volver'], "Volver", "Regresa al hub (también ESC)."),
    ]


def _pestanas_finanzas() -> tuple:
    from alpha_football.ui import finanzas_comun as FC
    return (_union(FC.rects_pestanas().values()), "Pestañas",
            "Resumen, objetivos, contratos, patrocinios y movimientos (Tab).")


# ---------------------------------------------------------------- patrocinios (v4.9.0)
def _ayuda_patrocinios(estado: dict) -> list:
    from alpha_football.ui import patrocinios_screen as PS
    r = PS._rects()
    return [
        _pestanas_finanzas(),
        (r['reputacion'], "Reputación", "Sube al cumplir objetivos y baja al fallarlos, descender o rescindir. Mejora las ofertas."),
        (_union([PS._rect_espacio(i) for i in range(3)]), "Espacios",
         "Camiseta, manga y estadio (con su letrero): marca, paga, avance y años. ← → o clic para elegir."),
        (PS.R_OFERTAS, "Ofertas", "Firma (F), firma con prima (P), pide +10% o +20% (1, 2) o rechaza (R). Vencen con la ventana."),
        (r['volver'], "Volver", "Regresa al hub (también ESC)."),
    ]


# ---------------------------------------------------------------- ojeador
def _ayuda_ojeador(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import ojeador_screen as O
    if (estado.get('_ojeador_recs') or (None, True))[1] == []:
        return _ayuda_mercado() + [
            (O.R_VACIO, "Manos vacías", "Nadie que puedas pagar mejora tu once. Cambia si vendes o si abre otra ventana."),
            (_union(O.rects_lineas()), "Lo que te urge", "La media del más flojo de cada línea. Clic o Enter: abre Negociar con esa línea."),
            (O._volver(), "Volver", "Regresa al hub (también ESC)."),
        ]
    # número de recomendaciones de la ventana (cacheadas en datos_carrera; recalcularlas cada frame es caro)
    n = len(((estado.get('datos_carrera') or {}).get('ojeador') or {}).get('recs') or []) or 3
    tarjetas, fichar, _favs = O._rects_tarjetas(n), O._rects_fichar(n), O._rects_favorito(n)
    return _ayuda_mercado() + [
        (_union(R(t.x, t.y, t.width, f.y - t.y - 6) for t, f in zip(tarjetas, fichar)), "Informes",
         "Refuerzos que puedes pagar hoy: a quién de tu once le ganan y qué riesgo traen. Clic o V: su ficha."),
        (_union(fichar), "Negociar", "Abre la negociación de fichaje del jugador de esa tarjeta."),
        (_union(_favs), "Favoritos",      # v0.4.27.0
         "Agrega el jugador a tu lista de FAVORITOS o lo quita (tecla F sobre la tarjeta con foco)."),
        (O._volver(), "Volver", "Regresa al hub (también ESC)."),
    ]


# ---------------------------------------------------------------- objetivos de la directiva
def _ayuda_objetivos(estado: dict) -> list:
    from alpha_football.ui import objetivos_screen as O
    if estado.get('objetivos_reglas_abierto'):     # v4.6.0
        return [(O.R_REGLAS, "Reglas", "Premio o multa según cómo termines, y qué cuenta como fallo. Clic o ESC cierra.")]
    return [      # v4.7.0: por secciones
        _pestanas_finanzas(),
        (O.R_TOP, "Directiva", "Qué pasaría si la temporada cerrara hoy, tu confianza, calificación y pedido."),
        (O.R_LOCAL, "Local", "Obligatorio. La fila de escudos es la tabla de hoy: tú, en negro; la raya roja, el último puesto que cumple."),
        (O.R_AYUDA_META, "Reglas", "Qué pasa si superas, cumples o fallas (tecla I)."),
        (O.R_FIN, "Finanzas", "Obligatorio. Las rayas rojas: el tope de sueldos y la caja mínima al cierre."),
        (O.R_INTER, "Internacional", "Extra: el camino de rondas hasta la bandera. En verde y rojo, lo que gana o pierde tu calificación."),
        (O.R_MARCA, "Marca", "Extra: meta de marca de la temporada: +4 / −3 de calificación."),
        (O.R_JUV, "Juveniles", "Extra: meta de juveniles de la temporada: +4 / −3 de calificación."),
        (O.R_CIUDAD, "Ciudad deportiva", "Extra: la obra que pide la directiva: +4 / −3 de calificación. El botón te lleva."),
        (O._volver(), "Volver", "Regresa al hub (también ESC)."),
    ]


# ---------------------------------------------------------------- correo
def _ayuda_correo(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import correo_screen as C
    msgs = C._mensajes(estado)
    volver = (C._volver(), "Volver", "Regresa a NOTIFICACIONES (también ESC).")
    if not msgs:
        return [(C.R_CARTA, "Sin cartas", "Las cartas llegan con los días. El botón (Enter) te lleva al calendario para avanzarlos."),
                (C.R_LISTA, "Quién escribirá", "Presidente, jugadores, médico, cantera y otros clubes: cada uno con su cara o su escudo."), volver]
    m = msgs[max(0, min(int(estado.get('correo_sel', 0) or 0), len(msgs) - 1))]
    its = [(C.R_LISTA, "Bandeja", "↑ ↓, clic o rueda. Papel claro y punto rojo: sin leer. Arriba, en rojo, lo que espera tu respuesta."),
           (C.R_MSG, "La carta", "RePág / AvPág o la rueda la bajan si es larga. En las listas, el jugador va en negrita."),
           (C.R_FOTO, "Quién escribe", "Si la carta trata de un jugador, clic en la foto o V abre su ficha.")]
    n = len((C._evento_pendiente(m) or {}).get('opciones') or [])
    if n:
        its.append((_union(C.rects_evento(n)), "Tú decides", "Clic, o → y Enter. Te espera: solo se cierra al acabar la temporada."))   # v0.4.10.0
    elif (m.get('accion') or {}).get('pantalla'):
        its.append((C._rect_accion(), "Acción", "Te lleva a lo que pide el mensaje (negociar, renovar, ofertas...). Enter."))
    its.append((C.R_BORRAR, "Borrar", "Tira la carta (Supr). Si esperaba respuesta, se da por dejada pasar."))
    its.append(volver)
    return its


def _ayuda_chat(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football import chats
    from alpha_football.ui import chat_screen as CH
    if estado.get('chat_borrar'):
        return [(CH.R_SI, "Borrar", "Se va toda la conversación. Lo que esperaba respuesta se decide solo."),
                (CH.R_NO, "Cancelar", "El chat se queda como está (también ESC).")]
    volver = (pygame.Rect(manga.R_VOLVER), "Volver", "Regresa a NOTIFICACIONES (también ESC).")
    todos = chats.lista(estado)
    if not todos:
        return [(CH.R_CONV, "Sin mensajes", "Los mensajes llegan con los días. El botón (Enter) te lleva al calendario para avanzarlos."), volver]
    chat = CH.abierto(estado, todos)
    its = [(CH.R_LISTA, "Tu gente", "Un chat por persona: ↑ ↓, clic o rueda. Arriba, quien espera respuesta. El número rojo es lo que no has leído."),
           (CH.R_CONV, "La conversación", "Todo lo que se han dicho. RePág / AvPág o la rueda la mueven. En letra chica, lo que cambió con tu respuesta."),
           (CH.R_CARA, "Con quién hablas", "Si es un jugador, clic en la cara o V abre su ficha.")]
    pend = CH.por_decidir(chat, estado)
    if pend:
        its.append((_union(CH.rects_respuestas(len(pend['evento']['opciones']))), "Tu respuesta", "Clic, o → y Enter. Te espera: solo se cierra al acabar la temporada."))
    elif CH.con_accion(estado, chat):
        its.append((CH.R_ACCION, "Acción", "Te lleva a lo que pide el mensaje (renovar, elegir capitán...). Enter."))
    its.append((CH.R_BORRAR, "Borrar chat", "Borra la conversación entera (Supr). Antes pregunta."))
    its.append(volver)
    return its


def _ayuda_notificaciones(estado: dict) -> list:     # v0.4.10.0
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import notificaciones_screen as NS
    sobres = [(NS.rect_todos(0), "Mensajes", "Lo personal: un chat con cada jugador y con el presidente."),
              (NS.rect_todos(1), "Correo del club", "Directiva, secretaría, médicos, cantera, patrocinadores y prensa."),
              (NS._volver(), "Volver", "Regresa al hub (también ESC).")]
    if not NS.en_orden(estado):
        return [(NS.R_PRIMERO, "Nadie escribe", "Avanza el día para que llegue correo, o mira qué te pide la directiva.")] + sobres
    return [(NS.R_PRIMERO, "Lo más urgente", "Primero lo que decides tú; si no hay, lo que tiene arreglo. Clic o Enter lo abre."),
            (NS.rect_ficha(), "Quién escribe", "Si trata de un jugador, clic en la foto o V abre su ficha."),
            (NS.R_GRUPOS, "Lo demás", "Por grupos: decides tú, tiene arreglo, sin leer y lo último. Clic abre cada uno.")] + sobres


def _ayuda_noticias(estado: dict) -> list:     # v0.4.23.0
    from alpha_football.ui import noticias_screen as NS
    if estado.get('_noticias_ficha'):          # v0.4.27.0: la ficha del jugador abierta desde una noticia
        rs = NS.rects_overlay_ficha()
        return [(NS.R_OVERLAY_FICHA, "Ficha del jugador", "Datos, contrato, atributos y estadísticas del jugador de la noticia."),
                (rs['favorito'], "Favoritos", "Agrega o quita al jugador de tu lista de FAVORITOS (tecla F); no aparece con tus propios jugadores."),
                (_union([rs['anterior'], rs['siguiente']]), "Otro jugador", "Con varios jugadores en la noticia: ← → pasan de uno a otro."),
                (rs['cerrar'], "Cerrar", "Vuelve a la noticia (Esc o Enter).")]
    return [(NS.R_LISTA, "Lista", "Noticias vigentes, las más recientes primero (mismo día: las importantes). Punto rojo = sin leer."),
            (NS.R_DETALLE, "Detalle", "El diario cambia según el medio que da la noticia. Clic en la foto o V: la ficha del jugador."),
            (NS.R_ACCION, "Botón", "Algunas noticias traen un atajo (por ejemplo ver los remates): clic o Enter."),
            (NS.rect_ver_ficha(), "Ver ficha",     # v0.4.27.0
             "Si la noticia trata de un jugador, abre su ficha (Enter). Con varios, ← → pasan de uno a otro."),
            (NS._volver(), "Volver", "Regresa al hub (también ESC).")]


# ---------------------------------------------------------------- despido / fin de contrato
def _ayuda_despido(estado: dict) -> list:
    from alpha_football.ui import despido_screen as D
    pend = estado.get('despido_pendiente') or {}
    n = len(D.items(pend))
    its = [(D.R_CABECERA, "Motivo", "Por qué terminó tu etapa en el club (despido o fin de contrato).")]
    if n:
        its.append((_union(D._rects_opciones(n)), "Ofertas de banquillo",
                    "Clubes que te quieren. Clic en una tarjeta para firmar allí tu nuevo contrato."))
    else:
        its.append((R(20, 180, 1240, 506), "Sin ofertas", "Nadie más te ofrece trabajo: clic en cualquier lado para seguir."))
    return its




def _ayuda_album(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import album_screen as AL
    from alpha_football.ui import manga as M
    volver = (M.R_VOLVER, "Volver", "Regresa al hub (también ESC).")
    if estado.get('album_ficha'):
        return [(AL.R_PERFIL, "Su historia", "Cómo llegó, cómo salió y dónde anda hoy."),
                (AL.R_CURVA, "Curva", "La media con la que llegó y cómo cerró cada temporada."),
                (AL.R_TEMPS, "Temporadas", "Liga y copas juntas; la columna Copa muestra la parte de copa. ↑ ↓ o rueda."),
                (AL.R_VITRINA, "Vitrina", "Títulos ganados estando en la plantilla y premios personales."),
                (_union([AL.R_ANTERIOR, AL.R_SIGUIENTE]), "Otro jugador", "← → pasan por la lista."),
                (AL.R_HOY, "Ficha de hoy", "Si sigue jugando, su ficha completa: atributos, contrato y estadísticas (V)."),
                (AL.R_CERRAR, "Cerrar", "Vuelve al álbum (también ESC)."), volver]
    tabs = (_union([AL.rect_tab(i) for i in range(3)]), "Pestañas", "Leyendas, todos los jugadores o año por año (1 2 3).")
    tab = estado.get('album_tab')
    if tab == 'jugadores':
        return [tabs, (_union([AL.rect_filtro(i) for i in range(4)]), "Filtros", "Todos, los que siguen, los que se fueron o la cantera (F)."),
                (AL.R_CLUB, "Club", "Solo los que jugaron contigo en ese club (C)."),
                (AL.R_TABLA, "Lista", "Clic en un título de columna ordena (S). Clic o Enter abre su historia; rueda para bajar."),
                (AL.R_CROMO, "Su cromo", "El elegido: cómo llegó y dónde acabó. V abre su ficha de hoy, si sigue jugando."), volver]
    from alpha_football import album as A
    datos = AL._datos(estado)
    if AL._anio_elegido(estado) is None or (tab != 'temporadas' and not A.hay_historia(datos['lista'])):
        return [tabs, (AL.rect_podio(0), "En blanco", "Con el primer partido se pega el primer cromo. El botón te lleva al calendario."), volver]
    if tab == 'temporadas':
        return [tabs, (_union([AL.R_ANIO_ANT, AL.R_ANIO_SIG]), "Los años", "Clic en un año o ← →. La cinta roja marca los años con título."),
                (AL.R_FIGURA, "Figura", "Quien más pesó ese año. Clic abre su historia."),
                (AL.R_ONCE, "Mejor once", "Los once con mejor temporada entre nota, partidos y goles."),
                (AL.R_CAMPANA, "Cómo te fue", "Puesto, puntos, goles y títulos de ese año."),
                (_union([AL.R_MEJORES, AL.R_MOVIMIENTOS]), "Mejores y movimientos", "Quién mandó en cada cosa, quién llegó y quién se fue. Clic en un nombre: su historia."), volver]
    return [tabs, (AL.R_CONTENIDO, "Podios", "Los tres primeros de cada récord contigo. Clic abre su historia."),
            (AL.R_TODOS, "Todos los cromos", "Cuántos has tenido. Clic los muestra en lista."), volver]


AYUDA['album_screen'] = _ayuda_album
AYUDA['historial_pases_screen'] = _ayuda_historial_pases
AYUDA['cantera_screen'] = _ayuda_cantera
AYUDA['ciudad_screen'] = _ayuda_ciudad
AYUDA['estadio_screen'] = _ayuda_estadio
AYUDA['crecimiento_screen'] = _ayuda_crecimiento
AYUDA['calendario_screen'] = _ayuda_calendario
AYUDA['patrocinios_screen'] = _ayuda_patrocinios
AYUDA['ojeador_screen'] = _ayuda_ojeador
AYUDA['objetivos_screen'] = _ayuda_objetivos
AYUDA['correo_screen'] = _ayuda_correo
AYUDA['chat_screen'] = _ayuda_chat
AYUDA['notificaciones_screen'] = _ayuda_notificaciones
AYUDA['noticias_screen'] = _ayuda_noticias
AYUDA['despido_screen'] = _ayuda_despido


# ---------------------------------------------------------------- historias de la carrera
def _ayuda_historia(estado: dict) -> list:
    from alpha_football.ui import historia_screen as S
    return [
        (S.R_PAGINA, "Las viñetas", "Los globos salen solos. Enter, clic o Esc los muestran todos y llevan a la decisión."),
        (S.R_CARTAS, "Tu decisión", "← → o 1 2 3 y Enter. Cambia lo que viene: moral, caja, directiva, hinchada..."),
        (pygame.Rect(manga.R_VOLVER), "Volver", "Con las tarjetas a la vista, Esc la deja para luego: se abre desde el Correo. "
                                             "A las 3 jornadas se decide sola."),
    ]


def _ayuda_libro(estado: dict) -> list:
    from alpha_football.ui import libro_screen as S
    return [
        (S.R_LISTA, "Historias", "Las que viviste y las que van en curso; las que faltan salen como «???». ↑ ↓ elige."),
        (S.R_HOJA, "La hoja", "Cada capítulo con lo que se dijo, lo que decidiste y, al acabar, tu final. ← → pasa hoja."),
        (pygame.Rect(manga.R_VOLVER), "Volver", "Regresa a donde estabas (también Esc)."),
    ]


AYUDA['historia_screen'] = _ayuda_historia
AYUDA['libro_screen'] = _ayuda_libro


# ---------------------------------------------------------------- finanzas
def _ayuda_finanzas(estado: dict) -> list:
    from alpha_football.ui import finanzas_screen as F
    if estado.get('espaldarazo_abierto'):      # v4.7.0: el espaldarazo vive en FINANZAS
        rs = F._rects_espaldarazo()
        return [
            (rs[0], "Trato chico", "Lo que te dan, la meta nueva y lo que devuelves (tecla 1)."),
            (rs[1], "Trato mediano", "Más dinero, meta dos pasos más alta (tecla 2)."),
            (rs[2], "Trato grande", "El mayor aporte, meta tres pasos más alta (tecla 3). Sube el tope salarial."),
            (F.R_FIRMAR, "Firmar", "Confirma el trato elegido (Enter). No se deshace."),
            (F.R_CANCELAR, "Cerrar", "Sale sin firmar nada (ESC)."),
        ]
    if estado.get('historial_trans_abierto'):      # v0.4.27.0: HISTORIAL DE TRANSACCIONES
        return [
            (F.R_LISTA, "Historial de transacciones",
             "Cada movimiento con su fecha real, el más reciente arriba. + entra, − en rojo sale."),
            (F.R_LISTA, "Qué incluye",
             "Taquilla, camisetas, patrocinio, salarios, fichajes, ventas, premios, multas e indemnizaciones."),
            (F.R_LISTA, "Desplazar", "Rueda del ratón o ↑ ↓ RePág AvPág."),
            (F._volver(), "Volver", "Regresa a FINANZAS (también T o ESC)."),
        ]
    from alpha_football import rescate as RES
    hay_rescate = RES.tiene_deuda(estado)
    its = [
        _pestanas_finanzas(),
        (F.R_VEREDICTO, "¿Voy bien?", "Qué pasaría con tu puesto si la temporada cerrara hoy."),
        (F.R_SALDO, "En caja y gasto", "Tu caja de hoy en grande, cuánto puedes gastar sin bajar del mínimo, sueldos libres y valor."),
        (F.R_PROY, "Cómo cierras", "Curva de la temporada hasta el cierre, el mínimo pedido y cuántas fechas aguantas a este ritmo."),
        (F.R_ALERTAS, "Qué hacer ahora", "Los problemas más urgentes, cada uno con su botón de acción directa. A la cuarta en rojo entra el rescate."),
        (F.R_LIBRO, "Entradas y salidas", "Balanza y barras por concepto a la misma escala. Al inicio muestra el ritmo previsto."),
    ]
    if hay_rescate:
        its.append((F.R_RESCATE, "Préstamo del presidente",
                    "Cuánto debes, cuota por jornada, cuotas restantes y botón PAGAR TODO (tecla P). Sin recargo antes del cierre."))
    its += [
        (F.R_ESPALDARAZO_COMPACTO if hay_rescate else F.R_ESPALDARAZO, "Espaldarazo",
         "Las tres ofertas lado a lado: te dan plata hoy, la meta sube y devuelves al cierre."),
        (F.R_CAM_COMPACTO if hay_rescate else F.R_CAMISETAS, "Venta de camisetas",      # v0.4.26.0
         "Popularidad 0-100, tus tres marcas y, con ¿DE QUIÉN? (tecla Z), quién vende y a quién quieren."),
        (F._volver(), "Volver", "Regresa al hub (también ESC)."),
    ]
    return its


# ---------------------------------------------------------------- negociación (por etapa)
def _ayuda_negociacion(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import negociacion_screen as N
    r = N._rects()
    neg = estado.get('neg') or {}
    etapa = neg.get('etapa', 'club')
    renovar = neg.get('modo') == 'renovar' or neg.get('club') is None
    its = [(N.R_INFO, "Jugador", "Comparación con tu titular, valor y contrato actual. Clic en la foto o V: su ficha."),
           (N.R_CLUB, "Conversación", "Lo que propones y lo que contestan. No hay límite de intentos.")]
    if neg.get('modo') != 'renovar':           # v0.4.27.0: seguir al jugador (los tuyos no)
        its.append((r['favorito'], "Favoritos", "Agrega al jugador a tu lista de FAVORITOS o lo quita (tecla F)."))
    if etapa == 'club' and not renovar:
        its += [
            (_union([r['monto_menos'], r['monto'], r['monto_mas']]), "Tu oferta",
             "Escribe la cifra con los números o súbela y bájala de a un 5% del precio."),
            (r['ofertar'], "Ofertar", "Envía la oferta al club: puede aceptar, pedir más o rechazar."),
            (r['clausula'], "Pagar cláusula", "Pagas la cláusula de rescisión: el club no puede negarse."),
        ]
    elif etapa == 'jugador':
        its += [
            (_union([r['sal_menos'], r['salario'], r['sal_mas']]), "Salario", "Sueldo anual que ofreces; en negrita si llega a lo que pide."),
            (_union([r['anios_menos'], r['anios'], r['anios_mas']]), "Años", "Duración del contrato (con 32+ años, hasta 2)."),
            (r['clau_ciclo'], "Cláusula", "Cicla la cláusula ×1.5 / ×2 / ×3; más alta = pide más salario."),
            (r['proponer'], "Proponer contrato", "Envía la propuesta al jugador."),
        ]
    else:
        its.append((N.R_JUG, "Resultado", "Cómo terminó la negociación."))
    its.append((r['volver'], "Cancelar / volver", "Sale de la negociación (también ESC)."))
    return its


# ---------------------------------------------------------------- contrato del DT (alta / renovación / ver)
def _ayuda_contrato_dt(estado: dict) -> list:
    from alpha_football.ui import contrato_dt_screen as C
    m = C.modo(estado)
    if m == 'ver':
        return [
            (C.R_PAPEL, "Tu contrato", "Lo que ganas por temporada y las que cubre: en negro la de hoy, tachadas las cumplidas."),
            (C.R_PLATA, "Tu alcancía", "Lo que has ganado en toda la carrera y cómo va tu renovación."),
            (C.R_CLUBES, "Por donde pasaste", "Tus cambios de club a lo largo de la carrera."),
            (C.R_VOLVER, "Volver", "Regresa al hub (también ESC)."),
        ]
    rs = C._rects(3)
    its = [(C.R_PAPEL, "El contrato", "Club, sueldo y temporadas de la versión elegida. Tu calificación sube el sueldo que ofrecen."),
           (rs[0], "1 año", "Más sueldo por temporada, menos estabilidad."),
           (rs[1], "2 años", "Opción equilibrada."),
           (rs[2], "3 años", "Más estabilidad, algo menos de sueldo. Flechas y Enter, o clic: firma sin preguntar.")]
    if m == 'renovacion':
        its.append((C.R_RECHAZAR, "Rechazar", "No renuevas: dejarás el club al final de la temporada."))
    if m != 'alta':
        its.append((C.R_VOLVER, "Volver", "Decides más tarde (también ESC)."))
    return its


# ---------------------------------------------------------------- veredicto de la directiva
def _ayuda_veredicto(estado: dict) -> list:
    from alpha_football.ui import veredicto_screen as V
    seguir = (V.R_CONTINUAR, "Continuar", "Enter, Espacio o clic para seguir.")
    if int(estado.get('veredicto_paso', 0) or 0) == 0:
        return [(V.R_CORREO, "Correo de la directiva", "La carta y tu boletín: cada objetivo superado, cumplido o perdido."),
                (V.R_CIFRAS, "Tus cifras", "Puesto final, premio o multa, calificación de DT y confianza."), seguir]
    return [(V.R_VEREDICTO, "Veredicto", "Lo que decidió la directiva, con los motivos y la meta."), seguir]


# ---------------------------------------------------------------- ofertas de banquillo
def _ayuda_ofertas_dt(estado: dict) -> list:
    if estado.get('ficha_mercado'):
        return _ayuda_ficha_mercado(estado)
    from alpha_football.ui import ofertas_dt_screen as O
    try:
        n = len(O.filas(estado))
    except Exception:
        n = 0
    dejas = (O.R_DEJAS, "Lo que dejas", "Tu club de hoy: puesto, confianza y tu calificación, que es la que atrae ofertas.")
    volver = (O.R_VOLVER, "Volver", "Regresa al hub (también ESC).")
    if not n:
        return [(O.R_VACIO, "Sin ofertas", "Si un club que va mal echa a su DT y tu calificación alcanza, te escribirá."), dejas, volver]
    return [
        (_union(O._fila(i) for i in range(n)), "Sobre la mesa", "↑ ↓ o clic para elegir. El número: las fechas que te quedan para decidir."),
        (R(O.R_EXP.x, O.R_EXP.y, O.R_EXP.width, 300), "El club", "Ciudad, liga, estadio, puesto, media, plata para fichar y por qué te llaman."),
        (R(O.R_EXP.x + 14, O.R_EXP.y + 318, 420, 200), "Qué piden y pagan", "La meta de liga y tu sueldo de allá (contrato de dos años) contra el de hoy."),
        (O.R_FIGURAS, "Con quién contarías", "Sus tres mejores. Clic abre su ficha (V, la del primero)."),
        (O.rect_aceptar(0), "Aceptar", "Dejas tu club y firmas con el nuevo."),
        (O.rect_rechazar(0), "Rechazar", "Descarta la oferta: contratan a otro."), dejas, volver,
    ]


AYUDA['finanzas_screen'] = _ayuda_finanzas
AYUDA['negociacion_screen'] = _ayuda_negociacion
AYUDA['contrato_dt_screen'] = _ayuda_contrato_dt
AYUDA['veredicto_screen'] = _ayuda_veredicto
AYUDA['ofertas_dt_screen'] = _ayuda_ofertas_dt


def _ayuda_tecnico(estado: dict) -> list:
    from alpha_football.ui import tecnico_screen as T
    return [
        (T.R_MARCO, "Tu técnico", "Cómo va quedando. Es quien sale en las noticias de tu club y en las ruedas de prensa."),
        (T.R_CAMPOS, "Qué cambiar", "Elige una parte: a la derecha salen todas sus opciones."),
        (T.R_OPCIONES, "Opciones", "Cada una dibujada sobre la cara de tu técnico. Pulsa la que quieras."),
        (_union((T.R_AZAR, T.R_ORIGINAL)), "Al azar y original", "Una cara cualquiera, o la que tenía antes de editarla."),
        (T.R_GUARDAR, "Empezar carrera" if T._al_crear(estado) else "Guardar",
         "Luego la cambias cuando quieras en Oficina." if T._al_crear(estado) else "Sin guardar no cambia nada."),
        (T.R_VOLVER, "Volver", "Sale; si hay cambios sin guardar, avisa primero (también ESC)."),
    ]


AYUDA['tecnico_screen'] = _ayuda_tecnico


def _ayuda_economia(estado: dict) -> list:
    from alpha_football.ui import economia_screen as E
    return [(E.R_HOJAS['holgada'], "Holgada", "La directiva te da presupuesto nuevo cada año."),
            (E.R_HOJAS['realista'], "Realista", "Vives de lo que ganas y ahorras. Mantener el club cuesta, y ascender sube los sueldos."),
            (E.R_HOJAS['estricta'], "Estricta", "Nadie pone plata, hay tope de gasto en plantilla y te sancionan si te pasas."),
            (E.R_FIRMAR, "Firmar", "Fija la hoja elegida para toda la carrera."),
            (E.R_VOLVER, "Volver", "Lo dejas para la próxima vez que cargues la partida.")]


AYUDA['economia_screen'] = _ayuda_economia


# ---------------------------------------------------------------- modo torneo
def _ayuda_torneo_libre(estado: dict) -> list:
    from alpha_football.ui import torneo_libre_screen as T
    ui = estado.get('tl') or {}
    vista = ui.get('vista', 'lista')
    volver = (manga.R_VOLVER, "Volver", "Un paso atrás sin perder lo elegido (también Esc).")
    seguir = (T.R_CONTINUAR, "Continuar", "Pasa al siguiente paso o empieza el torneo.")
    if vista == 'lista':
        return [(T.R_PLANTILLAS, "Listos para jugar", "Un botón y ya estás jugando: clubes sorteados, uno para ti y las reglas puestas."),
                (T.R_LISTA, "Tus torneos", "Pulsa el cartel para seguirlo donde quedó. «Borrar» lo quita (pregunta antes)."),
                (T.R_CREAR, "Crear torneo", "Nombre, color, trofeo, formato, equipos y reglas."),
                (T.R_PALMARES, "Palmarés", "Los campeones de los torneos que terminaste."), volver]
    if vista == 'equipos':
        return [(T.R_ORIGEN, "Clubes", "Toca un escudo para invitarlo o sacarlo. Filtra por país o por nombre. El número es su media."),
                (T.R_ELEGIDOS, "Los invitados", "Toca uno para manejarlo (★); otra vez y solo miras. La X lo saca."),
                (T.R_PREVIA_CHICA, "Así va quedando", "El cuadro, los grupos o la liga con lo que llevas elegido."),
                (R(24, 640, 640, 48), "Que decidan otros", "Completa al azar o con los mejores. «Equilibrar» trae rivales de tu nivel."),
                seguir, volver]
    if vista == 'torneo':
        return [(T.R_FRANJA, "Próximo partido",
                 "Juégalo, míralo o simúlalo (el partido, la fecha o todo). Antes del primero puedes cambiar de club."),
                (R(24, T.Y_TABS, 880, 36), "Pestañas", "Tabla o grupos, cuadro, resultados por fecha y goleadores."),
                (T.R_CONTENIDO, "El torneo", "Tu club va marcado. Todo se guarda solo después de cada partido."), volver]
    if vista in ('palmares', 'club'):
        return [volver]
    if vista == 'celebra':
        return [(T.R_CONTINUAR, "Continuar", "Enter adelanta la fiesta; otra vez, y vuelves al torneo.")]
    if vista in ('formato', 'reglas'):
        return [(T.R_PREVIA, "Así va quedando", "Cambia con cada opción que tocas."), seguir, volver]
    return [seguir, volver]


AYUDA['torneo_libre_screen'] = _ayuda_torneo_libre


# ---------------------------------------------------------------- retos
def _ayuda_retos(estado: dict) -> list:
    from alpha_football.ui import retos_screen as T
    ui = estado.get('retos') or {}
    vista = ui.get('vista', 'galeria')
    volver = (manga.R_VOLVER, "Volver", "Un paso atrás (también Esc).")
    if vista == 'galeria':
        return [(T.rect_tomo(0).union(T.rect_tomo(13)), "Los retos",
                 "Flechas o rueda cambian el protagonista; Enter abre su página. Debajo, tu vitrina de 42 medallas."),
                (T.R_SPLASH, "El protagonista", "De qué va, su dificultad (balones) y qué pide cada medalla. El reto del día es el tomo HOY."),
                (T.R_JUGAR_YA.union(T.R_HISTORIA), "Jugar", "JUGAR va directo al partido; «Ver la historia» abre su página con reglas y camino."),
                (pygame.Rect(T.R_ESTANTE.x + 6, T.R_ESTANTE.y + 3, 440, 34), "Filtros", "Todos, los que no has jugado o los que te deben el oro."), volver]
    if vista == 'reto':
        a_medias = ui.get('sel') in ((ui.get('datos') or {}).get('curso') or {})
        cero = [(T.R_REINICIAR, "Empezar de cero", "Borra lo que llevas en este reto (pregunta antes).")] if a_medias else []
        return [(T.R_REGLAS, "Reglas", "Lo que cambia en este reto. Nada de esto toca tu carrera."),
                (T.R_MEDALLAS, "Medallas", "Tres metas. Ganar una de arriba te da también las de abajo."),
                (T.R_CAMINO, "Tu camino", "El partido que viene y cómo vas. Se guarda solo después de cada partido."),
                (T.R_JUGAR, "Jugar", "Abre el partido: puedes armar el once, jugarlo en vivo o simularlo."), *cero, volver]
    if vista == 'mercado':
        return [(T.R_LISTA_OFERTA, "La lista de precios", "Toca para fichar o soltar. Un portero, cuatro defensas, tres medios y tres delanteros."),
                (T.R_ARMAR, "Armar solo", "Un once que cabe en el presupuesto, por si no quieres pensar."),
                (T.R_LISTO, "Listo", "Se enciende con once jugadores y sin pasarte de plata."), volver]
    if vista == 'final':
        return [(T.R_REPETIR, "Reintentar", "Vuelve a la página del reto para intentarlo otra vez."),
                (T.R_OTRO, "Siguiente reto", "El próximo que todavía te debe medallas."),
                (T.R_GALERIA, "Volver a los retos", "A la portada, con tu vitrina al día.")]
    return [volver]


AYUDA['retos_screen'] = _ayuda_retos


# ---------------------------------------------------------------- gala de premios (v0.4.17.0)
def _ayuda_gala(estado: dict) -> list:
    from alpha_football.ui import gala_balon_screen as G
    return [
        (G.R_PREMIO, "Premio", "Qué premio se entrega, de qué temporada y la fecha de la gala."),
        (G.R_GANADOR, "Ganador", "El ganador con su club, su liga y sus números; la etiqueta avisa si juega en tu club."),
        (G.R_PODIO, "Podio", "Segundo y tercer puesto; en tinta los de tu club."),
        (G.R_CONTINUAR, "Continuar", "Enter, Espacio o clic para seguir."),
    ]


AYUDA['gala_balon_screen'] = _ayuda_gala


# ---------------------------------------------------------------- dirección de equipo (normal / en vivo / rival)
def _items_direccion(estado: dict, en_partido: bool) -> list:
    from alpha_football.ui import team_screen as T
    if estado.get('team_ordenes') is not None:
        from alpha_football.ui import ordenes_panel
        return ordenes_panel.ayuda(estado)
    rc = T._rects_cabecera()
    its = [
        (rc['form_box'], "Formación", "Clic para elegir el dibujo táctico en la lista (también teclas [ y ])."),
        (rc['form_ayuda'], "Tácticas afines", "Las tácticas que encajan con esta formación: con una de ellas rindes un poco más."),
        (_union([rc['tact_prev'], rc['tact_box'], rc['tact_next']]), "Estilo", "Estilo de juego del DT (teclas - y =). La familiaridad sube jugándolo."),
        (_union(rc['ment_' + m] for m in T.MENTALIDADES), "Mentalidad", "De autobús a todo o nada: más ataque = más goles a favor y en contra (, y .)."),
        (T.R_ORDENES, "Órdenes", "Palancas, papeles, marca al crack, balón parado y las zonas: bandas y presión (tecla P)."),
    ]
    if en_partido:
        its += [
            (rc['ok'], "Reanudar", "Vuelve al partido con los cambios hechos (Enter)."),
            (rc['cancel'], "Deshacer", "Revierte lo hecho desde que abriste la dirección (ESC)."),
            (T._CAMPO, "Campo", "Media, cara, apellido, puesto y energía. ! = rinde menos ahí. Clic en dos titulares: cambian de puesto."),
        (_union([T.R_VER_FICHA, T.R_COMPARAR]), "Ficha y comparar",
         "Elige un jugador: FICHA abre todos sus datos (tecla V) y COMPARAR lo pone al lado de otro (tecla X)."),
        (_union([T.R_COBRA_LIBRES, T.R_COBRA_CORNERS]), "Balón parado",
         "Elige un jugador y márcalo para que cobre tiros libres o córners; sin marca, cobra el de mejor técnica."),
            (T._FICHA, "Ficha", "Datos y nota en vivo del jugador."),
            (T._FICHA, "Energía", "Amarilla: menos de 75. Desde 70 rinde menos; en rojo (<55) cae el doble de rápido."),
            (T._FICHA, "Flecha de forma", "Arriba: juega mejor y progresa rápido. A la derecha: normal. Abajo: juega peor. Sale de sus notas y su moral."),
            (_union(T.rect_tarjeta_banco(n) for n in range(10)), "Banco",
             "Titular y luego suplente = cambio (máx. 5; el que sale no vuelve a entrar)."),
        ]
        return its
    its += [
        (rc['auto'], "Auto", "Arma el mejor once para la formación elegida (tecla A)."),
        (rc['ok'], "Confirmar", "Guarda la alineación y vuelve (Enter)."),
        (rc['cancel'], "Cancelar", "Descarta los cambios y vuelve (ESC)."),
        (T._CAMPO, "Campo", "Media, cara, apellido, puesto y energía. ! = rinde menos ahí. Clic en uno y luego en otro: se cambian."),
        (_union([T.R_VER_FICHA, T.R_COMPARAR]), "Ficha y comparar",
         "Elige un jugador: FICHA abre todos sus datos (tecla V) y COMPARAR lo pone al lado de otro (tecla X)."),
        (_union([T.R_COBRA_LIBRES, T.R_COBRA_CORNERS]), "Balón parado",
         "Elige un jugador y márcalo para que cobre tiros libres o córners; sin marca, cobra el de mejor técnica."),
        (T.R_CAPITAN, "Capitán", "La cinta (tecla C). A más rango de líder, más rinde el resto. En rojo: le queda grande la cinta."),
        (T._FICHA, "Ficha", "Atributos y estado del jugador."),
        (T._FICHA, "Energía", "Amarilla: menos de 75. Desde 70 rinde menos; en rojo (<55) cae el doble de rápido."),
        (T._FICHA, "Flecha de forma", "Arriba: juega mejor y progresa rápido. A la derecha: normal. Abajo: juega peor. Sale de sus notas y su moral."),
        (_union(T.rect_tarjeta_banco(n) for n in range(10)), "Banco / reservas", "Los 10 convocados; con VER RESERVAS, el resto de la plantilla."),
        (T.R_BANCO_TOGGLE, "Ver reservas", "Alterna entre el banco y las reservas (tecla R); ◀ ▶ pasan de página."),
    ]
    if estado.get('team_contexto') != 'amistoso':
        its.append((T.R_TACTICAS, "Tácticas guardadas",
                    "Tres casillas con formación, estilo, mentalidad, órdenes, once y cobradores: guardar y aplicar (tecla T)."))
    return its


def _ayuda_team(estado: dict) -> list:
    from alpha_football.ui import team_screen as T
    obj = estado.get('team_equipo_objetivo')
    mi = (estado.get('amis_mio') or estado.get('amis_local')) if estado.get('team_contexto') == 'amistoso' else estado.get('mi_equipo')
    if obj is not None and obj is not mi:
        return [
            (T.R_VISOR_LISTA, "Plantilla rival", "Todos los jugadores del rival con posición y media (solo lectura)."),
            (T.R_VISOR_CAMPO, "Once probable", "Los 11 mejores del rival por posición en su formación."),
            (T.R_VISOR_VOLVER, "Volver a mi once", "Sale del visor y vuelve al prepartido."),
        ]
    if estado.get('team_ficha') is not None:
        from alpha_football.ui import ficha_jugador as FJ
        return _ayuda_ficha_grande(FJ, 1)
    if estado.get('capitan_ventana') is not None:
        return _ayuda_capitan(estado)
    if estado.get('team_tacticas') is not None:
        from alpha_football.ui import tacticas_ventana as V
        return [(V.rect_nombre(0), "Nombre", "Clic y escribe; Enter lo deja."),
                (V.rect_boton(0, 'aplicar'), "Aplicar", "Pone esa táctica (teclas 1, 2 y 3). Si falta alguien, entra el mejor de su puesto."),
                (V.rect_boton(0, 'guardar'), "Guardar aquí", "Guarda en la casilla lo que tienes puesto ahora."),
                (V.R_CERRAR, "Cerrar", "Vuelve a Dirección (Esc).")]
    return _items_direccion(estado, False)


AYUDA['team_screen'] = _ayuda_team


# ---------------------------------------------------------------- partido (vivo / descanso / penales / final)
def _ayuda_partido(estado: dict) -> list:
    from alpha_football.ui import match_screen as M
    sim = estado.get('sim_estado', 'jugando')
    if estado.get('sim_rival_abierto'):
        p = M.R_RIVAL_PANEL
        return [
            (R(p.x + 14, p.y + 60, 734, 564), "Su cancha", "Nota y piernas (barra) de cada uno. Triángulo: entró de cambio. Punteado: hueco. Flecha gris: ataca por ahí."),
            (R(p.x + 14, p.y + 632, 734, 50), "Éntrale por aquí", "Su lado más flojo ahora mismo y la razón. Es la flecha roja de la cancha."),
            (R(p.x + 760, p.y + 60, 478, 250), "Su figura", "El de mejor nota del partido. A ese, dos encima."),
            (R(p.x + 760, p.y + 320, 478, 94), "El plan", "Su DT, formación, estilo y qué tan lanzado está."),
            (R(p.x + 760, p.y + 424, 478, 200), "Cambios y banco", "Los que ya movió y los mejores que le quedan."),
            (M.R_RIVAL_VOLVER, "Volver", "Sigue el partido (R, Esc o Enter)."),
        ]
    if sim == 'medio_tiempo' and not estado.get('sim_descanso_equipo') and not estado.get('sim_tactico_abierto'):
        return [
            (M.R_MARCADOR, "Marcador", "Cómo va el partido y quién ha marcado."),
            (M.R_DESCANSO_DATOS, "Los números", "Posesión, remates, atajadas, faltas, tarjetas y los mejores de cada equipo hasta ahora."),
            (M.R_DESCANSO_EQUIPO, "Ajustar mi equipo", "Abre la dirección: formación, estilo y cambios para lo que sigue (tecla T). En la prórroga tienes un cambio más."),
            (M.R_DESCANSO_RIVAL, "Ver al rival", "Cómo está parado, quién es su figura y por dónde entrarle (tecla R)."),
            (M.R_DESCANSO_SEGUIR, "A la prórroga" if estado['sim_ctx'].prorroga else "Al segundo tiempo", "Sigue con lo que ya tienes puesto (Enter)."),
        ]
    if sim == 'medio_tiempo' or estado.get('sim_tactico_abierto'):
        return _items_direccion(estado, True)          # dirección en vivo (misma pantalla que DIRECCIÓN)
    if (sim == 'finalizado' and estado.get('sim_penales_sel') is not None
            and not estado.get('sim_penales_resuelto')):
        return [
            (R(M.R_PENALES.x, M.R_PENALES.y, M.R_PENALES.width, 90), "Definición por penales",
             "Ni la prórroga lo resolvió: se define desde el punto penal."),
            (M.R_PENALES_LISTA, "Cobradores",
             "Elige a los cinco primeros, en orden. Nadie repite hasta que pateen todos los que están en la cancha."),
            (M.R_PENALES_DEFINIR, "Definir en penales", "Lanza la tanda con los cobradores elegidos."),
        ]
    if sim == 'finalizado':   # v4.1.0: post-partido
        from alpha_football.ui import postpartido as PP
        return [
            (_union([PP.R_TAB_CALIF, PP.R_TAB_TABLA, PP.R_TAB_RES, PP.R_TAB_CAMINO]), "Pestañas",
             "← → cambian: notas, tu liga o copa, los demás resultados y por dónde atacó cada equipo."),
            (PP.R_PANEL, "Detalle", "Nota de cada jugador con goles, asistencias, tarjetas, lesiones y cambios. ↑ ↓ desplazan."),
            (PP.R_CONSECUENCIAS, "Lo que te deja", "Tu puesto en la tabla y las bajas de tu equipo."),
            (PP.R_CONTINUAR, "Continuar", "Vuelve al hub (también Enter)."),
        ]
    if estado.get('sim_cambio_forzado') is not None:
        return [(M.R_SELECTOR, "Cambio por lesión", "Se lesionó un jugador tuyo: elige quién entra (↑ ↓ + Enter o clic). Sin cambios, te dan uno extra por partido.")]
    its = [
        (M.R_MARCADOR, "Marcador", "Equipos, mentalidades, goles y minuto. P pausa el partido; con esta ayuda abierta el reloj también se detiene."),
        (M.R_VINETA, "La jugada", "Lo que está pasando y su protagonista, con su cara y su dorsal."),
        (M.R_TRANSMISION, "Relato", "Lo último, en grande. Goles, tarjetas y lesiones detienen el reloj: Enter, A o un clic en el gol lo saltan."),
        (M.R_VELOCIDAD, "Velocidad", "El ritmo del reloj: x1, x2 o x5 (la tecla V pasa de uno a otro)."),
        (M.R_NUMEROS, "Así va el partido", "Posesión, remates, tiros al arco y tarjetas de lo que ya se jugó."),
    ]
    if estado.get('mi_equipo') is not None or estado.get('amis_local') is not None:
        its += [
            (M.R_TACTICA, "Táctica", "Pausa y abre la dirección en vivo: formación, estilo y hasta 5 cambios (tecla T)."),
            (M.R_RIVAL, "Rival", "Pausa y muestra su cancha: notas, piernas, tarjetas, por dónde ataca y por dónde entrarle (tecla R)."),
            (_union(M._rects_tira_mentalidad()), "Mentalidad", "Cambia la actitud al instante sin pausar (teclas 1 a 5)."),
            (M.R_SEGUNDO, "Tu segundo entrenador", "Avisa qué cambió el rival. Hazle caso (6 y 7) hasta 5 veces. La Sala de análisis lo afina."),
            (M.R_CAMBIO, "El cambio que pide", "Te avisa quién está fundido o con amarilla y quién puede entrar. La tecla 8 hace el cambio."),
        ]
    return its


AYUDA['match_screen'] = _ayuda_partido


# ---------------------------------------------------------------- copa internacional (por pestaña y tipo)
_TEXTO_CONTENIDO_COPA = {
    ('liga_grupos', 'champions'): "Los 36: banda negra 1º-8º a octavos, gris 9º-24º al playoff, punteada a casa. G, E y P: últimos 5.",
    ('liga_grupos', 'libertadores'): "Los 8 grupos: 1º y 2º, sobre la raya gruesa, van a octavos. Tu grupo, con borde rojo.",
    ('llaves', 'champions'): "De los dos lados hacia la final. En tinta quien pasó, con el global; en rojo, el camino de tu club.",
    ('llaves', 'libertadores'): "De los dos lados hacia la final. En tinta quien pasó, con el global; en rojo, el camino de tu club.",
    ('estadisticas', 'champions'): "Podio de goleadores, asistencias y vallas invictas de la copa; los tuyos, en tinta.",
    ('estadisticas', 'libertadores'): "Podio de goleadores, asistencias y vallas invictas de la copa; los tuyos, en tinta.",
}


def _ayuda_copa(estado: dict) -> list:
    from alpha_football.ui import copa_screen as S
    tipo = estado.get('copa_vista') if estado.get('copa_vista') in ('champions', 'libertadores') else 'champions'
    pestana = estado.get('copa_pestana') if estado.get('copa_pestana') in S.PESTANAS else 'liga_grupos'
    its = [
        (S.R_BANDA, "Estado de la copa", "Fase en juego o campeón, y cómo va tu club."),
        (S.R_BANDA, nombre_copa('intercontinental'),     # v0.4.26.0
         f"Diciembre, una semana tras la final de {nombre_copa('libertadores')}: su campeón contra el de Europa."),
        (S.R_BANDA, "Final y premios",
         "Partido único (empate = penales). El campeón cobra $20M y el finalista $6M."),
        (S.R_BANDA, "Si la juegas", "Aparece en tu calendario y se juega desde JUGAR."),
        (S.R_SELECTOR_COPA, f"{nombre_copa('champions')} / {nombre_copa('libertadores')}", "Alterna la copa que ves (tecla C)."),
        (_union(S.rect_pestana(p) for p in S.PESTANAS), "Pestañas", "Fase de liga o grupos, llaves, partidos y estadísticas (1-4 o ← →)."),
    ]
    if pestana == 'partidos':
        its += [
            (_union([S.R_FECHA_ANT, S.R_FECHA_SIG]), "Fecha", "< > (o ← →) cambian la fecha: cada una se juega tras una jornada de liga."),
            (R(S.R_CONTENIDO.x, S.R_FECHA_ANT.bottom + 8, S.R_CONTENIDO.width, S.R_CONTENIDO.bottom - S.R_FECHA_ANT.bottom - 8),
             "Partidos", "Resultados de la fecha elegida (o los que faltan jugar); el tuyo resaltado."),
        ]
    else:
        its.append((S.R_CONTENIDO, {'liga_grupos': "Fase de liga" if tipo == 'champions' else "Grupos", 'llaves': "Llaves",
                                    'estadisticas': "Estadísticas"}[pestana],
                    _TEXTO_CONTENIDO_COPA.get((pestana, tipo), "Contenido de la copa.")))
    its.append((S.R_VOLVER, "Volver", "Regresa al hub (también ESC). Tu partido de copa se juega desde JUGAR."))
    return its          # v0.4.26.0: sin "Simular resto" (el botón ya no existe)


AYUDA['copa_screen'] = _ayuda_copa


def _ayuda_copa_nacional(estado: dict) -> list:
    from alpha_football.ui import copa_nacional_screen as S
    return [
        (_union(S.rect_pais(i) for i in range(len(S.paises_visibles()))), "País",
         "Elige de qué país ver la copa (← →; M vuelve al tuyo). El tuyo lleva una raya roja."),
        (S.R_CABEZA, "La copa", "Su nombre, en qué ronda va y quién la ganó la última vez."),
        (S.R_CUADRO, "La llave", "Partido único, empate = penales. Juega en casa el más modesto y la final es neutral. "
                                 "Tu camino va en negro."),
        (S.R_PIE, "Lo tuyo", "Tu próximo cruce, lo que paga cada ronda y lo que pide la directiva."),
        (S.R_VOLVER, "Volver", "Regresa al hub (también ESC). Tu partido de copa se juega desde JUGAR."),
    ]


AYUDA['copa_nacional_screen'] = _ayuda_copa_nacional
