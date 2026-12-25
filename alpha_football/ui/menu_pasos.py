# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — DIBUJO DE LOS PASOS DEL MENÚ
País › División › Equipo › DT (y el amistoso) y las partidas guardadas, en estilo Manga. Solo dibuja: los clics
y las teclas los atiende menu.py, que usa los rects de aquí (también la ayuda de la tecla H).
"""
from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Any, Optional

import pygame

from alpha_football import crecimiento, identidad, paises as _paises
from alpha_football.ui import camiseta, escenas_menu as E, manga as M, navegacion, personajes

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════ rects
R_CABECERA = pygame.Rect(0, 0, 1280, 72)
R_VOLVER_ABAJO = pygame.Rect(20, 652, 190, 46)        # país / división (alta y amistoso)
R_EQUIPO_VOLVER = pygame.Rect(20, 652, 190, 46)
R_AMIS_VOLVER = pygame.Rect(20, 652, 190, 46)
R_AMIS_OTRO_PAIS = pygame.Rect(222, 652, 190, 46)
R_ACCION = pygame.Rect(960, 652, 300, 46)             # la acción principal (el único rojo)
R_CREAR_DIVISION = pygame.Rect(20, 564, 1240, 78)     # crear tu propio club (Nueva partida)
R_EQUIPO_CREAR = pygame.Rect(222, 652, 250, 46)
R_INFO_PAIS = pygame.Rect(848, 92, 412, 550)
R_INFO_CLUB = pygame.Rect(660, 92, 600, 550)
R_DT_NOMBRE = pygame.Rect(20, 120, 600, 52)
R_DT_NAC_LIBRE = pygame.Rect(20, 488, 600, 48)
R_DT_CONFIRMAR = pygame.Rect(960, 652, 300, 46)
R_DT_VOLVER = pygame.Rect(20, 652, 190, 46)
R_DT_FICHA = pygame.Rect(660, 92, 600, 550)
R_CARGA_VOLVER = pygame.Rect(20, 652, 190, 46)


def columnas_paises() -> int:
    return 3 if len(_paises.PAISES) > 6 else 2


def rects_paises() -> list:
    """Grilla de países (3 columnas), a la izquierda de la información."""
    n, cols = len(_paises.PAISES), columnas_paises()
    filas = max(1, -(-n // cols))
    ancho, alto = (812 - (cols - 1) * 10) // cols, min(150, (550 - (filas - 1) * 10) // filas)
    return [pygame.Rect(20 + (i % cols) * (ancho + 10), 92 + (i // cols) * (alto + 10), ancho, alto) for i in range(n)]


def rects_division(amistoso: bool = False, n: int = 2) -> tuple:
    """Las dos viñetas: 1ª y 2ª división (una sola, centrada, si el país no tiene 2ª).
    En Nueva partida son más bajas: debajo va «crea tu propio club»."""
    alto = 550 if amistoso else 460
    if n == 1:
        return (pygame.Rect(335, 92, 610, alto),)
    return pygame.Rect(20, 92, 610, alto), pygame.Rect(650, 92, 610, alto)


def rects_equipos(n: int, amistoso: bool = False) -> list:
    """Grilla de clubes de 2 columnas (12 clubes → 6 filas)."""
    filas = max(6, -(-n // 2))
    paso = 552 // filas
    return [pygame.Rect(20 + (i % 2) * 316, 92 + (i // 2) * paso, 306, paso - 10) for i in range(n)]


def rects_nacionalidades(n: int = 10) -> list:
    return [pygame.Rect(20 + (i % 2) * 305, 216 + (i // 2) * 48, 295, 40) for i in range(n)]


def rects_slots_carga() -> list:
    """(slot, botón BORRAR) de los 5 slots."""
    return [(pygame.Rect(20, 92 + i * 110, 1108, 102), pygame.Rect(1140, 146 + i * 110, 120, 44)) for i in range(5)]


def rects_copias() -> list:
    """El botón COPIAS de cada casilla, encima de BORRAR."""
    return [pygame.Rect(1140, 96 + i * 110, 120, 44) for i in range(5)]


R_COPIAS_VENTANA = pygame.Rect(280, 160, 720, 400)
R_COPIAS_CERRAR = pygame.Rect(520, 490, 240, 48)
R_COPIA_SI = pygame.Rect(380, 490, 240, 48)
R_COPIA_NO = pygame.Rect(660, 490, 240, 48)


def rect_copia(i: int) -> pygame.Rect:
    return pygame.Rect(300, 260 + i * 70, 680, 60)


def texto_fecha_copia(copia: dict) -> str:
    """'24/12/2026 18:05' de cuando se guardó la copia."""
    try:
        return datetime.fromisoformat(copia['fecha_guardado']).strftime('%d/%m/%Y %H:%M')
    except (KeyError, TypeError, ValueError):
        return "fecha desconocida"


def rects_migas(n: int) -> list:
    return [pygame.Rect(1262 - (n - i) * 202, 14, 196, 44) for i in range(n)]


# ════════════════════════════════════════════════════════════ datos
_CLUBES: dict = {}


def clubes(tipo: str, division: int) -> list:
    """Los clubes de una liga (de la base editada o de los datos) sin preparar la liga entera."""
    try:
        from alpha_football.ui.menu import _leer_db_editada
        ruta = _paises.RUTA_DB_EDITADA
        clave = (tipo, division, os.path.getmtime(ruta) if os.path.exists(ruta) else None)
        r = _CLUBES.get(clave)
        if r is None:
            datos = _paises.cargar_datos_liga(tipo, division)
            r = list(datos.equipos) if datos is not None else []
            editados = _leer_db_editada().get(_paises.clave_db(tipo, division))
            if isinstance(editados, list) and editados:
                r = (editados + r[len(editados):])[:_paises.EQUIPOS_POR_LIGA]
            _CLUBES[clave] = r
        return r
    except Exception as e:
        logger.error(f"No se pudieron leer los clubes de {tipo} ({division}ª): {e}")
        return []


def nombre_de(club: Any) -> str:
    return str(club.get('nombre', '')) if isinstance(club, dict) else str(getattr(club, 'nombre', club))


def nombre_copa(tipo: str) -> str:
    if not _paises.copa_de_liga(tipo):
        return 'ninguna, solo gloria local'
    region = (_paises.pais_de(tipo) or {}).get('region')
    tipo_copa = {'europa': 'champions', 'sudamerica': 'libertadores'}.get(region)
    return _paises.nombre_copa(tipo_copa) if tipo_copa else 'la copa internacional'


def ficha_club(estado: dict, liga: Any, equipo: Any) -> dict:
    """Lo que se enseña de un club antes de elegirlo (se calcula una vez por liga)."""
    cache = estado.get('_menu_fichas')
    if cache is None or cache[0] is not liga:
        cache = estado['_menu_fichas'] = (liga, {}, {})
    ficha = cache[1].get(equipo.id)
    if ficha is not None:
        return ficha
    ficha = {'media': getattr(equipo, 'ovr_promedio', 0), 'figura': None, 'dorsal': None, 'salto': 0,
             'presupuesto': int(getattr(equipo, 'balance', 0) or 0), 'objetivo': ''}
    tipo, division = getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1
    try:
        figura = personajes.figura(equipo)
        if figura is not None:
            ficha['figura'] = figura
            ficha['dorsal'] = identidad.dorsales(equipo).get(figura.id)
            ficha['salto'] = personajes.salto(cache[2], figura, liga.equipos)
    except Exception as e:
        logger.error(f"No se pudo leer la figura de {equipo.nombre}: {e}")
    try:   # el mismo presupuesto (sin el ±10 % del azar) y el mismo objetivo que tendrá la carrera
        from alpha_football.mercado_ia import presupuesto_realista

        class _Medio:
            uniform = staticmethod(lambda a, b: 1.0)
        ficha['presupuesto'] = presupuesto_realista(tipo, division, getattr(equipo, 'estrellas', 3.0), _Medio)
        from alpha_football.directiva import objetivo_por_ranking
        from alpha_football.ui.copa_screen import cupos_copa
        ranking = sorted(liga.equipos, key=lambda e: -getattr(e, 'ovr_promedio', 0))
        ventaja = ranking[0].ovr_promedio - ranking[1].ovr_promedio if len(ranking) > 1 else 0
        r = next(i + 1 for i, e in enumerate(ranking) if e is equipo)
        ficha['objetivo'] = objetivo_por_ranking(r, len(ranking), division, cupos_copa(tipo), ventaja,
                                                 exigente=True)[2]
    except Exception as e:
        logger.error(f"No se pudo calcular el objetivo de {equipo.nombre}: {e}")
    try:
        from alpha_football import ciudad
        niveles = ciudad.niveles_de_club(equipo, tipo, division)
        ficha['ciudad'] = ciudad.nivel_general(niveles)
        mejor = max(niveles, key=lambda k: niveles[k])
        ficha['ciudad_mejor'] = ciudad.INSTALACIONES[mejor]['nombre'] if niveles[mejor] > ficha['ciudad'] else ''
    except Exception as e:
        logger.error(f"No se pudo leer la ciudad de {equipo.nombre}: {e}")
    fundado = estado.get('club_fundado')
    if fundado and fundado['club'] is equipo:          # tu club: el dinero y la meta que pactaste
        ficha.update(presupuesto=int(equipo.balance), objetivo=fundado['borrador']['meta']['texto'])
    cache[1][equipo.id] = ficha
    return ficha


def _dinero(v) -> str:
    return f"{'-' if v < 0 else ''}${abs(v) / 1_000_000:.1f}M"


def _estrellas(v) -> str:
    n = max(0, min(5, int(float(v or 0) + .5)))
    return "★" * n + "☆" * (5 - n)


# ════════════════════════════════════════════════════════════ piezas comunes
def cabecera(screen, titulo: str, migas: list, mouse) -> None:
    """Franja de tinta con el título y el camino. `migas`: [(rótulo, valor, 'hecho' | 'aqui' | 'falta')]."""
    pygame.draw.rect(screen, M.TINTA, R_CABECERA)
    ancho = (rects_migas(len(migas))[0].x - 40) if migas else 800
    M.texto(screen, titulo, (22, 38), 40, 'titulo', M.PAPEL, 'midleft', ancho, 24)
    for (rotulo, valor, como), r in zip(migas, rects_migas(len(migas))):
        encima = como == 'hecho' and r.collidepoint(mouse)
        if como == 'hecho':
            navegacion.registrar(r, rotulo)
        if como == 'aqui':
            M.tira(screen, r, M.PAPEL, 12)
        else:
            M.tira(screen, r, M.GRIS if encima else M.TINTA, 12, M.PAPEL if como == 'hecho' else M.GRIS)
        color = M.TINTA if como == 'aqui' else M.PAPEL if como == 'hecho' else M.APAGADO
        if como == 'hecho' and valor:
            M.texto(screen, rotulo, (r.centerx, r.y + 12), 14, color=M.GRIS_CLARO, ancla='center')
            M.texto(screen, valor, (r.centerx, r.y + 30), 18, 'negrita', color, 'center', r.width - 30, 14)
        else:
            M.texto(screen, rotulo, r.center, 19, 'negrita', color, 'center', r.width - 30)


def pie(screen, mouse, volver: pygame.Rect, accion: str = '', activo: bool = True, pista: str = '',
        rect_accion: pygame.Rect = R_ACCION, foco_volver: bool = False, hasta: int = 0) -> None:
    pygame.draw.rect(screen, M.TINTA, (0, 646, 1280, 74))
    M.boton(screen, volver, "VOLVER", volver.collidepoint(mouse) or foco_volver)
    if accion:
        M.boton(screen, rect_accion, accion, rect_accion.collidepoint(mouse), activo=activo, principal=True, px=22)
    if pista:
        izq = hasta or volver.right + 16
        der = rect_accion.x - 16 if accion else 1260
        M.texto(screen, pista, ((izq + der) // 2, volver.centery), 16, color=M.GRIS_CLARO, ancla='center', ancho=der - izq)


def _fondo(screen, color: tuple) -> None:
    """El color del paso, bajo la cabecera."""
    pygame.draw.rect(screen, color, (0, R_CABECERA.bottom, 1280, 720 - R_CABECERA.bottom))


def _apagar(screen, r: pygame.Rect, cuanto: int = 120) -> None:
    """Baja la luz de lo que no está elegido."""
    def crear():
        s = pygame.Surface(r.size, pygame.SRCALPHA)
        s.fill((0, 0, 0, cuanto))
        return s
    screen.blit(M.capa(('apagado', r.size, cuanto), crear), r)


def _franja(screen, r: pygame.Rect, alto: int, titulo: str, derecha: str = '', fondo=M.TINTA, letra=M.PAPEL,
            px: int = 40) -> None:
    cab = pygame.Rect(r.x, r.y, r.width, alto)
    pygame.draw.rect(screen, fondo, cab)
    pygame.draw.rect(screen, M.TINTA, cab, M.BORDE)
    w = 0
    if derecha:
        w = M.texto(screen, derecha, (cab.right - 16, cab.centery), 18, color=letra, ancla='midright', ancho=190).width
    M.texto(screen, titulo, (cab.x + 16, cab.centery + 2), px, 'titulo', letra, 'midleft', cab.width - w - 44, 22)


# ════════════════════════════════════════════════════════════ país
def pintar_paises(screen, foco: int, mouse) -> None:
    """Un mural de banderas: la elegida encendida, las demás a media luz; al lado, su liga."""
    _fondo(screen, (18, 34, 58))
    for i, (pais, r) in enumerate(zip(_paises.PAISES, rects_paises())):
        elegido = i == foco
        screen.blit(E.bandera(pais['liga_id'], r.width, r.height - 44), r)
        if not elegido:
            _apagar(screen, r, 90 if r.collidepoint(mouse) else 130)
        cinta = pygame.Rect(r.x, r.bottom - 44, r.width, 44)
        pygame.draw.rect(screen, M.PAPEL if elegido else M.TINTA, cinta)
        M.texto(screen, pais['nombre'], (r.x + 14, cinta.centery + 2), 34, 'titulo', M.TINTA if elegido else M.PAPEL, 'midleft',
                r.width - 28, 24)
        if elegido:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(10, 10), 5)
    pais = _paises.PAISES[foco % len(_paises.PAISES)]
    tipo, r = pais['liga_id'], R_INFO_PAIS
    pygame.draw.rect(screen, M.PAPEL, r)
    screen.blit(E.bandera(tipo, r.width, 170), r)
    M.texto(screen, pais['nombre'], (r.x + 20, r.y + 210), 62, 'titulo', ancla='midleft', ancho=r.width - 40, minimo=34)
    y = r.y + 262
    for division in (1, 2) if _paises.tiene_2a(tipo) else (1,):
        d = M.texto(screen, f"{division}ª", (r.x + 20, y), 32, 'titulo', ancla='midleft')
        M.texto(screen, _paises.nombre_liga(tipo, division), (d.right + 12, y), 18, 'negrita', ancla='midleft',
                ancho=r.right - d.right - 32, minimo=14)
        y += 34
    n = _paises.EQUIPOS_POR_LIGA
    M.texto(screen, f"{n} equipos, {_paises.num_jornadas(n)} jornadas. Copa: {nombre_copa(tipo)}", (r.x + 20, y + 4), 17, color=M.GRIS,
            ancla='midleft', ancho=r.width - 40, minimo=14)
    lista = clubes(tipo, 1)[:12]
    if not lista:
        M.texto(screen, "Todavía sin clubes. Los están fichando.", (r.x + 20, r.bottom - 90), 17, color=M.GRIS, ancla='midleft',
                ancho=r.width - 40)
    for k, club in enumerate(lista):
        screen.blit(camiseta.insignia(club, 54), (r.x + 22 + k % 6 * 63, r.bottom - 146 + k // 6 * 68))


# ════════════════════════════════════════════════════════════ división
_TEXTO_DIVISION = {
    1: ("La élite: más plata y menos paciencia.", "Los primeros van a la copa. Los últimos, al descenso."),
    2: ("El barro: canchas feas y sueños grandes.", "Los dos primeros suben a 1ª."),
}


def pintar_division(screen, tipo: str, foco: int, crear: bool = False) -> None:
    """La 1ª dorada y la 2ª de barro: la elegida con luz y marco, la otra apagada."""
    _fondo(screen, (30, 26, 24))
    textos = dict(_TEXTO_DIVISION)
    if not _paises.tiene_2a(tipo):
        textos[1] = ("Aquí nadie baja: no hay a dónde.", "Sin 2ª división ni copa internacional. Pura vitrina.")
    n_div = 2 if _paises.tiene_2a(tipo) else 1
    for division, r in zip((1, 2), rects_division(not crear, n_div)):
        elegida = division - 1 == foco
        color, letra = ((232, 178, 44), M.TINTA) if division == 1 else ((112, 70, 36), M.PAPEL)
        alto = r.height - 270
        pygame.draw.rect(screen, color, r)
        E.poner(screen, (r.x, r.y, r.width, alto), ('division', division), E.division(division), color, True)
        M.texto(screen, f"{division}ª", (r.x + 24, r.y + alto // 2 - 24), 130, 'titulo', letra, 'midleft')
        ls, px = M.lineas_que_caben(_paises.nombre_liga(tipo, division) if tipo else "división", 330, 26, 'titulo', 2, 18)
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (r.x + 24, r.y + alto - 20 - (len(ls) - 1 - k) * 25), px, 'titulo', letra, 'midleft', 330)
        pygame.draw.rect(screen, M.PAPEL, (r.x, r.y + alto, r.width, 270))
        y = r.y + alto
        M.texto(screen, textos[division][0], (r.x + 24, y + 28), 24, 'negrita', ancla='midleft', ancho=r.width - 48)
        M.texto(screen, textos[division][1], (r.x + 24, y + 58), 17, color=M.GRIS, ancla='midleft', ancho=r.width - 48)
        lista = clubes(tipo, division)[:12]
        if not lista:
            M.texto(screen, "Todavía sin clubes en esta división.", (r.x + 24, y + 120), 18, color=M.GRIS, ancla='midleft')
        for k, club in enumerate(lista):
            camiseta.dibujar(screen, club, (r.x + 72 + k % 6 * 93, y + 122 + k // 6 * 92), 82)
        if elegida:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(10, 10), 5)
        else:
            _apagar(screen, r, 130)
    if crear:
        _pintar_crear(screen, foco == n_div)


def _pintar_crear(screen, elegido: bool) -> None:
    """La banda de «crea tu propio club», debajo de las divisiones."""
    r = R_CREAR_DIVISION
    navegacion.registrar(r, "Crear mi club")
    pygame.draw.rect(screen, E.MODOS['editor'][0] if elegido else (58, 42, 84), r)
    if elegido:
        pygame.draw.rect(screen, M.PAPEL, r.inflate(10, 10), 5)
    color, segundo = M.PAPEL, (226, 214, 244)
    from alpha_football.ui import escudos
    nuevo = {'nombre': "Tu club", 'identidad': {'principal': '#C8102E', 'secundario': '#FFFFFF',
                                                 'escudo': ['moderno', 'banda', 'estrella', 'corona']}}
    img = escudos.insignia(nuevo, 60)
    screen.blit(img, img.get_rect(center=(r.x + 58, r.centery)))
    M.texto(screen, "Crea tu propio club", (r.x + 108, r.centery + 2), 46, 'titulo', color, 'midleft', 420)
    M.texto(screen, "Escudo, ciudad, rivales, plata y una historia.", (r.x + 560, r.centery - 13), 19, 'negrita',
            color, 'midleft', 660)
    M.texto(screen, "Tu club nace y toma la plaza de uno de la liga.  (tecla C)", (r.x + 560, r.centery + 16), 17,
            color=segundo, ancla='midleft', ancho=660)


# ════════════════════════════════════════════════════════════ equipo
def pintar_equipos(screen, estado: dict, liga, foco: int, local=None) -> None:
    equipos = list(getattr(liga, 'equipos', None) or [])
    _fondo(screen, (38, 38, 40))
    if not equipos:
        M.vineta(screen, (20, 92, 1240, 120), M.TONO)
        M.texto(screen, "Esta liga no tiene clubes todavía.", (640, 152), 22, 'negrita', ancla='center')
        return
    for i, (eq, r) in enumerate(zip(equipos, rects_equipos(len(equipos)))):
        elegido = i == foco
        fondo = E.color_de(eq) if elegido else M.PAPEL        # el elegido se viste con los colores del club
        pygame.draw.rect(screen, fondo, r)
        color = E.letra_sobre(fondo)
        segundo = color if elegido else M.GRIS
        if elegido:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(8, 8), 4)
        screen.blit(camiseta.insignia(eq, 52), (r.x + 10, r.centery - 26))
        M.texto(screen, eq.nombre, (r.x + 72, r.centery - 13), 28, 'titulo', color, 'midleft', r.width - 82, 18)
        d = M.texto(screen, _estrellas(eq.estrellas), (r.x + 72, r.centery + 17), 18, color=color, ancla='midleft')
        es_local = local is not None and eq.id == local.id
        M.texto(screen, "ya es el local" if es_local else f"Media {ficha_club(estado, liga, eq)['media']}",
                (d.right + 14, r.centery + 17), 16, color=segundo, ancla='midleft')
    _pintar_club(screen, estado, liga, equipos[min(foco, len(equipos) - 1)], local)


def _pintar_club(screen, estado, liga, eq, local) -> None:
    r, f = R_INFO_CLUB, ficha_club(estado, liga, eq)
    tono = E.color_de(eq)
    pygame.draw.rect(screen, M.PAPEL, r)
    pygame.draw.rect(screen, tono, (r.x, r.y, r.width, 298))
    _franja(screen, r, 58, eq.nombre, getattr(eq, 'ciudad', ''))
    zona = pygame.Rect(r.x + 300, r.y + 62, 296, 236)
    figura = f['figura']
    camiseta.dibujar(screen, eq, (r.x + 150, r.y + 178), 'grande', f['dorsal'])
    if figura is not None:
        img = personajes.busto(figura, eq.nombre, 236, f['salto'], camiseta=personajes.tela(eq))
        screen.blit(img, img.get_rect(midbottom=(zona.centerx, zona.bottom)))
    nombre = f"La figura: {figura.nombre_completo}, {figura.puesto} · media {figura.overall}" \
        if figura is not None else "Sin figura a la vista."
    M.texto(screen, nombre, (r.centerx, r.y + 318), 19, 'negrita', ancla='center', ancho=r.width - 32)
    try:
        from alpha_football.estilos import NOMBRE_ESTILO, normalizar_estilo
        estilo = NOMBRE_ESTILO.get(normalizar_estilo(eq.estilo_dt), eq.estilo_dt)
    except Exception as e:
        logger.error(f"Error al leer el nombre del estilo: {e}")
        estilo = eq.estilo_dt
    datos = (("Presupuesto", "unos " + _dinero(f['presupuesto'])), (_estrellas(eq.estrellas), crecimiento.texto(eq)),
             ("Media", str(f['media'])), ("Estilo", estilo), ("Ciudad dep.", f"Niv. {f['ciudad']}" if f.get('ciudad') else "—"))
    anchos, x = (140, 132, 62, 140, 94), r.x + 16
    for (rotulo, valor), w in zip(datos, anchos):
        M.texto(screen, rotulo, (x, r.y + 352), 15, color=M.GRIS, ancla='midleft')
        M.texto(screen, valor, (x, r.y + 382), 32, 'titulo', ancla='midleft', ancho=w - 12, minimo=18)
        x += w
    caja = pygame.Rect(r.x + 16, r.y + 414, r.width - 32, 120)
    pygame.draw.rect(screen, M.TINTA, caja)
    if 'amis_phase' in estado and estado.get('menu_step', '').startswith('amistoso'):
        _pintar_cara_a_cara(screen, caja, eq, local)
        return
    M.texto(screen, "La directiva pide", (caja.x + 14, caja.y + 24), 18, 'texto', M.GRIS_CLARO, 'midleft')
    ls, px = M.lineas_que_caben(f['objetivo'] or "Sobrevivir.", caja.width - 24, 36, 'titulo', 2, 24)
    for k, linea in enumerate(ls):
        M.texto(screen, linea, (caja.x + 14, caja.y + 58 + k * 34), px, 'titulo', M.PAPEL, 'midleft')


def _pintar_cara_a_cara(screen, caja, eq, local) -> None:
    lados = ((local or eq, "Local", caja.x + 140), (eq if local else None, "Visitante", caja.right - 140))
    for club, rotulo, cx in lados:
        M.texto(screen, rotulo, (cx, caja.y + 18), 15, color=M.GRIS_CLARO, ancla='center')
        if club is None:
            M.texto(screen, "Por elegir", (cx, caja.y + 70), 30, 'titulo', M.PAPEL, 'center')
            continue
        camiseta.dibujar(screen, club, (cx, caja.y + 58), 62)
        M.texto(screen, club.nombre, (cx, caja.y + 102), 17, 'negrita', M.PAPEL, 'center', ancho=200)
    M.texto(screen, "VS", caja.center, 48, 'titulo', M.PAPEL, 'center')


# ════════════════════════════════════════════════════════════ DT
def pintar_dt(screen, estado: dict, liga, equipo, nacionalidades: list, mouse) -> None:
    """Formulario del técnico (izquierda) y su presentación (derecha)."""
    _fondo(screen, M.TONO)
    M.texto(screen, "Tu nombre", (20, 104), 18, 'negrita', ancla='midleft')
    navegacion.registrar(R_DT_NOMBRE, campo='texto', principal=True)
    M.campo(screen, R_DT_NOMBRE, estado.get('dt_nombre', ''), estado.get('dt_focus') == 'name',
            "Escribe tu nombre…", registrar=False)
    M.texto(screen, "Nacionalidad", (20, 196), 18, 'negrita', ancla='midleft')
    libre = estado.get('dt_nac_custom', '').strip()
    for pais, r in zip(nacionalidades, rects_nacionalidades(len(nacionalidades))):
        sel = estado.get('dt_nac_sel') == pais and not libre
        M.boton(screen, r, pais, r.collidepoint(mouse), marcado=sel)
        if sel and estado.get('dt_focus') == 'lista':
            pygame.draw.rect(screen, M.ROJO, r.inflate(8, 8), 3)
    M.texto(screen, "Otra nacionalidad", (20, 470), 18, 'negrita', ancla='midleft')
    M.campo(screen, R_DT_NAC_LIBRE, estado.get('dt_nac_custom', ''), estado.get('dt_focus') == 'nac',
            "Escribe otra…")

    r = R_DT_FICHA
    pygame.draw.rect(screen, M.PAPEL, r)
    _franja(screen, r, 58, "Presentación oficial", getattr(liga, 'nombre', ''))
    if equipo is None:
        return
    pygame.draw.rect(screen, E.color_de(equipo), (r.x, r.y + 58, r.width, 240))
    f = ficha_club(estado, liga, equipo)
    zona = pygame.Rect(r.x + 3, r.y + 62, r.width - 6, 236)
    camiseta.dibujar(screen, equipo, (zona.centerx - 110, zona.centery), 'grande')
    from alpha_football import tecnico
    from alpha_football.ui import tecnico_screen
    cara = estado.get('tecnico_borrador') or tecnico.de_fabrica(estado.get('dt_nombre', '').strip())
    q = pygame.Rect(zona.right - 214, zona.y + 12, 190, 212)
    screen.blit(tecnico_screen.cara(cara, *q.size), q)
    pygame.draw.rect(screen, M.TINTA, q, M.BORDE)
    screen.blit(camiseta.insignia(equipo, 64), (r.x + 18, r.y + 72))
    nombre = estado.get('dt_nombre', '').strip() or "El Profe sin nombre"
    M.texto(screen, nombre, (r.centerx, r.y + 332), 46, 'titulo', ancla='center', ancho=r.width - 40, minimo=26)
    nac = libre or estado.get('dt_nac_sel', '')
    M.texto(screen, f"Nuevo técnico de {equipo.nombre}" + (f" · {nac}" if nac else ""), (r.centerx, r.y + 370), 19,
            ancla='center', ancho=r.width - 32, minimo=15)
    pygame.draw.line(screen, M.TINTA, (r.x + 16, r.y + 396), (r.right - 16, r.y + 396), 2)
    M.texto(screen, "Presupuesto", (r.x + 16, r.y + 418), 15, color=M.GRIS, ancla='midleft')
    M.texto(screen, "unos " + _dinero(f['presupuesto']), (r.x + 16, r.y + 448), 32, 'titulo', ancla='midleft')
    M.texto(screen, "La directiva pide", (r.x + 236, r.y + 418), 15, color=M.GRIS, ancla='midleft')
    ls, px = M.lineas_que_caben(f['objetivo'] or "Sobrevivir.", r.width - 252, 30, 'titulo', 2, 20)
    for k, linea in enumerate(ls):
        M.texto(screen, linea, (r.x + 236, r.y + 448 + k * 30), px, 'titulo', ancla='midleft')
    M.texto(screen, "La hinchada ya está preguntando quién es usted.", (r.centerx, r.y + 524), 16, color=M.GRIS,
            ancla='center', ancho=r.width - 32)


# ════════════════════════════════════════════════════════════ partidas guardadas
MESES = ('ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic')


def texto_guardado(iso: str) -> str:
    """'12 dic 2026, 18:40' en la hora del computador."""
    try:
        d = datetime.fromisoformat(str(iso)).astimezone()
        return f"{d.day} {MESES[d.month - 1]} {d.year}, {d:%H:%M}"
    except (TypeError, ValueError):
        return "sin fecha"


def pintar_slots(screen, cabeceras: list, foco: int, mouse) -> None:
    _fondo(screen, (18, 40, 72))
    for i, (r, r_borrar) in enumerate(rects_slots_carga()):
        hdr = cabeceras[i] if i < len(cabeceras) else None
        elegido = i == foco
        pygame.draw.rect(screen, E.MODOS['cargar'][0] if elegido else M.PAPEL if hdr else (34, 60, 98), r)
        color, segundo = (M.PAPEL, (214, 228, 246)) if elegido or not hdr else (M.TINTA, M.GRIS)
        if elegido:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(8, 8), 4)
        if not hdr:
            M.texto(screen, f"Slot {i + 1} libre", (r.x + 108, r.centery - 10), 30, 'titulo', color, 'midleft')
            M.texto(screen, "Aquí cabe otra leyenda.", (r.x + 108, r.centery + 18), 16, color=segundo, ancla='midleft')
            M.texto(screen, str(i + 1), (r.x + 54, r.centery), 46, 'titulo', segundo, 'center')
            continue
        club = str(hdr.get('equipo_nombre', '—'))
        propia = hdr.get('identidad')
        screen.blit(camiseta.insignia({'nombre': club, 'identidad': propia}, 72), (r.x + 18, r.centery - 36))
        M.texto(screen, club, (r.x + 108, r.y + 32), 36, 'titulo', color, 'midleft', 350, 20)
        M.texto(screen, f"DT {hdr.get('dt_nombre', '—')}", (r.x + 108, r.y + 62), 17, 'negrita', color, 'midleft', 350)
        M.texto(screen, f"Slot {i + 1} · {hdr.get('nombre_partida', 'Partida')}", (r.x + 108, r.y + 84), 15,
                color=segundo, ancla='midleft', ancho=350, minimo=14)
        x = r.x + 480
        M.texto(screen, f"Temporada {hdr.get('temporada', 1)}", (x, r.y + 32), 30, 'titulo', color, 'midleft', 190)
        M.texto(screen, f"Jornada {hdr.get('jornada', 1)}", (x, r.y + 62), 17, color=color, ancla='midleft')
        M.texto(screen, f"Saldo {_dinero(int(hdr.get('presupuesto', 0) or 0))}", (x, r.y + 84), 15, color=segundo,
                ancla='midleft', ancho=190)
        x = r.x + 690
        M.texto(screen, "Último resultado", (x, r.y + 20), 15, color=segundo, ancla='midleft')
        M.texto(screen, hdr.get('ultimo_resultado') or "Sin partidos que contar", (x, r.y + 46), 20, 'negrita', color,
                'midleft', r.right - x - 14, 15)
        M.texto(screen, "Guardada " + texto_guardado(hdr.get('fecha_guardado')), (x, r.y + 82), 15, color=segundo,
                ancla='midleft', ancho=r.right - x - 14)
        M.boton(screen, r_borrar, "BORRAR", r_borrar.collidepoint(mouse))
