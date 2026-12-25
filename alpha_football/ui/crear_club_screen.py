# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — CREAR MI CLUB (los pasos de Nueva partida)
Historia › Nombre › Escudo › Plaza › Rivales › Números › Fundar, y de ahí al DT como siempre. La mesa toma el color de la
historia elegida y, desde el nombre, el del club; encima van hojas de papel con lo que se elige y la vista previa.
La lógica vive en alpha_football/club_propio.py; aquí se dibuja y se atienden clics y teclas. menu.py llama a
`render` cuando menu_step empieza por 'club_'. El foco por flechas y control es el de ui/navegacion.py.
"""
from __future__ import annotations

import copy
import logging
import math
import random
from types import SimpleNamespace
from typing import Any

import pygame

from alpha_football import club_propio as CP, crecimiento, identidad, rutas
from alpha_football.data.identidad_clubes import DISENOS
from alpha_football.ui import camiseta, dos_tintas as D, escudos, figuras_tinta as F, historia_piezas as Z
from alpha_football.ui import manga as M, menu_pasos, navegacion

logger = logging.getLogger(__name__)

PASOS = ('club_historia', 'club_nombre', 'club_escudo', 'club_plaza', 'club_rivales', 'club_numeros', 'club_resumen')
ROTULOS = ("Historia", "Nombre", "Escudo", "Plaza", "Rivales", "Números", "Fundar")
TITULOS = ("¿QUÉ CLUB ES?", "BAUTÍZALO", "ESCUDO Y UNIFORME", "TOMA UNA PLAZA", "¿CON QUIÉN HAY PIQUE?",
           "PLATA, PLANTEL Y METAS", "LA FUNDACIÓN")

# ════════════════════════════════════════════════════════════ rects
R_VOLVER = pygame.Rect(20, 652, 170, 46)
R_SORPRESA = pygame.Rect(200, 652, 220, 46)
R_YA = pygame.Rect(740, 652, 210, 46)
R_SIGUIENTE = pygame.Rect(960, 652, 300, 46)
R_HISTORIA = pygame.Rect(640, 86, 620, 554)
CAMPOS = (('nombre', "Nombre del club", CP.MAX_NOMBRE), ('corto', "Nombre corto (tabla y marcador)", CP.MAX_CORTO),
          ('ciudad', "Ciudad", CP.MAX_CIUDAD), ('estadio', "Estadio", CP.MAX_ESTADIO))
R_PREVIA = pygame.Rect(668, 84, 592, 558)
R_VISTA = pygame.Rect(836, 82, 424, 564)
MOTIVOS = ('ninguno', 'iniciales') + tuple(sorted(escudos.MOTIVOS))
MOTIVOS_POR_PAGINA = 26
DETALLES = (('borde', "Borde"), ('corona', "Corona"), ('estrellas1', "1 estrella"), ('estrellas3', "3 estrellas"),
            ('aureola', "Aureola"), ('disco', "Disco"), ('inv', "Invertir"))
_ARRIBA = ('corona', 'aureola', 'estrellas1', 'estrellas3')         # solo un adorno encima a la vez
COLORES = ('#FFFFFF', '#111111', '#8A8D91', '#C8102E', '#7B1831', '#F15A22', '#FFD100', '#C9A227',
           '#8CC63F', '#007A33', '#00A3A1', '#6CB4EE', '#0057B8', '#0B1F4D', '#5B2A86', '#F06EAA')
QUE_COLOR = (('principal', "Principal"), ('secundario', "Secundario"), ('alterna', "Alterna"))


def rects_migas() -> list:
    return [pygame.Rect(182 + i * 154, 13, 150, 44) for i in range(len(PASOS))]


def rects_historias() -> list:
    return [pygame.Rect(20, 86 + i * 80, 604, 72) for i in range(len(CP.ORDEN_HISTORIAS))]


def rect_campo(i: int) -> pygame.Rect:
    return pygame.Rect(20, 126 + i * 104, 500 if i >= 2 else 620, 52)


def rect_sortear_campo(i: int) -> pygame.Rect:
    return pygame.Rect(530, 126 + i * 104, 110, 52)


def rects_siluetas() -> list:
    return [pygame.Rect(20 + (i % 8) * 56, 114 + (i // 8) * 50, 50, 46) for i in range(len(escudos.SILUETAS))]


def rects_repartos() -> list:
    return [pygame.Rect(20 + i * 61, 240, 56, 48) for i in range(len(escudos.DIVISIONES))]


def rects_motivos() -> list:
    return [pygame.Rect(20 + (i % 13) * 61, 320 + (i // 13) * 52, 56, 48) for i in range(MOTIVOS_POR_PAGINA)]


R_MOTIVOS_ANTES = pygame.Rect(690, 292, 44, 26)
R_MOTIVOS_DESPUES = pygame.Rect(764, 292, 44, 26)


def rects_detalles() -> list:
    return [pygame.Rect(20 + i * 113, 428, 108, 34) for i in range(len(DETALLES))]


def rects_que_color() -> list:
    return [pygame.Rect(20 + i * 136, 470, 130, 34) for i in range(len(QUE_COLOR))]


def rects_colores() -> list:
    return [pygame.Rect(20 + i * 49, 510, 44, 34) for i in range(len(COLORES))]


def rects_disenos() -> list:
    return [pygame.Rect(20 + i * 98, 568, 92, 74) for i in range(len(DISENOS))]


def rects_divisiones() -> list:
    return [pygame.Rect(20, 92, 430, 132), pygame.Rect(20, 234, 430, 132)]


def rects_plazas(n: int = 12) -> list:
    return [pygame.Rect(470 + (i % 2) * 398, 126 + (i // 2) * 86, 392, 78) for i in range(n)]


def rects_rivales(liga: int, n: int, ligas: int) -> list:
    """Filas de los candidatos a rival de la columna `liga` (0 o 1). Con una sola liga, en dos columnas."""
    if ligas == 1:
        return [pygame.Rect(20 + (i % 2) * 410, 130 + (i // 2) * 84, 400, 76) for i in range(n)]
    return [pygame.Rect(20 + liga * 410, 126 + i * 43, 400, 40) for i in range(n)]


def rects_elegidos() -> list:
    return [pygame.Rect(856, 130 + i * 140, 404, 128) for i in range(CP.MAX_RIVALES)]


def rect_quitar(i: int) -> pygame.Rect:
    r = rects_elegidos()[i]
    return pygame.Rect(r.right - 104, r.bottom - 42, 92, 32)


def rect_control(i: int) -> tuple:
    """(◀, ▶) del control i de la pantalla de números."""
    y = 102 + i * 74
    return pygame.Rect(200, y, 48, 48), pygame.Rect(496, y, 48, 48)


def rects_metas(n: int) -> list:
    return [pygame.Rect(800, 156 + i * 54, 444, 46) for i in range(n)]


# ════════════════════════════════════════════════════════════ entrada y datos
def entrar(estado: dict, division=None) -> None:
    """Desde Nueva partida (país ya elegido). Lo que ya habías armado para ese país se conserva."""
    pais = estado.get('selected_country_id', '')
    b = estado.get('club_nuevo')
    if not b or b.get('pais') != pais:
        b = estado['club_nuevo'] = CP.borrador_nuevo(pais, division)
        b['identidad']['escudo'] = sortear_escudo(random.Random(b['semilla']))
    elif division:
        b['division_elegida'] = division
        CP.ajustar_division(b)
    estado['club_desde'] = estado.get('menu_step', 'select_division')
    estado['club_campo'] = None
    estado['menu_step'] = PASOS[0]


def sortear_escudo(rng: random.Random) -> list:
    return [rng.choice(list(escudos.SILUETAS)), rng.choice(escudos.DIVISIONES),
            rng.choice(sorted(escudos.MOTIVOS)), rng.choice(('', 'borde', 'corona', 'estrellas1', ''))]


def sorprender(estado: dict) -> None:
    b, paso = estado['club_nuevo'], estado['menu_step']
    rng = random.Random()
    if paso == 'club_historia':
        CP.aplicar_historia(b, rng.choice([h for h in CP.ORDEN_HISTORIAS if h not in (b['historia'], 'personalizada')]))
    elif paso == 'club_nombre':
        b['escrito'] = []
        CP.sortear_ciudad(b, rng)
        CP.sortear_estadio(b, rng)
        CP.sortear_nombre(b, rng)
        estado['club_campo'] = None
    elif paso == 'club_escudo':
        CP.sortear_identidad(b, rng, sortear_escudo(rng))
    elif paso == 'club_rivales':
        liga = liga_plaza(estado)
        todos = [e.nombre for l in ligas_pais(estado) for e in l.equipos if e.nombre != b['reemplaza']]
        clasico = rng.choice([e.nombre for e in liga.equipos if e.nombre != b['reemplaza']])
        b['rivales'] = [clasico] + rng.sample([n for n in todos if n != clasico], 2)


def ligas_pais(estado: dict) -> list:
    """Las ligas del país (1ª y, si hay, 2ª), cargadas una vez. Solo se leen: al fundar se copia la elegida."""
    from alpha_football.ui.menu import load_division_teams
    b = estado['club_nuevo']
    cache = estado.get('_club_ligas')
    if not cache or cache[0] != b['pais']:
        ligas = []
        for division in (1, 2) if CP.ultima_division(CP.tipo_de(b)) == 2 else (1,):
            liga = load_division_teams(b['pais'], division)
            if liga is not None:
                liga.division = division
                ligas.append(liga)
        cache = estado['_club_ligas'] = (b['pais'], ligas)
    return cache[1]


def liga_plaza(estado: dict):
    """La liga donde va a entrar el club, con lo que depende de ella ya puesto."""
    b = estado['club_nuevo']
    ligas = ligas_pais(estado)
    liga = next((l for l in ligas if l.division == b['division']), ligas[-1])
    CP.completar(b, liga)
    return liga


def club_de_muestra(b: dict) -> dict:
    return {'nombre': b['nombre'], 'identidad': b['identidad']}


def plantilla_de_muestra(estado: dict) -> list:
    b, liga = estado['club_nuevo'], liga_plaza(estado)
    media = CP.media_objetivo(liga.equipos, b['params']['calidad'], liga.tipo)
    clave = (b['semilla'], b['historia'], tuple(b['params'].values()), media)
    cache = estado.get('_club_plantilla')
    if not cache or cache[0] != clave:
        cache = estado['_club_plantilla'] = (clave, CP.construir_plantilla(b, liga.tipo, media))
    return cache[1]


def fundar(estado: dict) -> bool:
    """Arma la liga con el club dentro y pasa a crear el DT. False si falta algo (deja el aviso)."""
    b = estado['club_nuevo']
    motivo = CP.validar(b)
    if motivo:
        _avisar(estado, motivo)
        estado['menu_step'] = 'club_nombre'
        return False
    try:
        liga = copy.deepcopy(liga_plaza(estado))
        club, viejo = CP.preparar(b, liga)
    except Exception as e:
        logger.error(f"No se pudo fundar el club: {e}", exc_info=True)
        _avisar(estado, "No se pudo fundar el club. Prueba con otra plaza.")
        return False
    estado['club_fundado'] = {'borrador': copy.deepcopy(b), 'viejo': viejo, 'club': club,
                              'antes': {k: estado.get(k) for k in _ANTES}}
    estado['selected_liga_obj'] = liga
    estado['selected_division'] = b['division']
    estado['pending_equipo'] = club
    estado['menu_step'] = 'dt_setup'
    estado['club_campo'] = None
    estado.setdefault('dt_nombre', "")
    estado.setdefault('dt_nac_sel', "")
    estado['dt_focus'] = 'name'
    return True


_ANTES = ('selected_liga_obj', 'selected_division', 'pending_equipo')


def fundado(estado: dict):
    """Los datos del club recién armado, si es el que está esperando técnico."""
    f = estado.get('club_fundado')
    return f if f and f['club'] is estado.get('pending_equipo') else None


def deshacer(estado: dict) -> None:
    """Se vuelve atrás desde el DT: la liga y la plaza quedan como estaban."""
    f = estado.pop('club_fundado', None)
    if f:
        estado.update(f['antes'])


def _avisar(estado: dict, texto: str) -> None:
    estado['menu_error'] = texto
    estado['menu_error_ticks'] = pygame.time.get_ticks()


def _ir(estado: dict, paso: str) -> None:
    estado['menu_step'] = paso
    estado['club_campo'] = None


def _volver(estado: dict) -> None:
    i = PASOS.index(estado['menu_step'])
    _ir(estado, PASOS[i - 1] if i else estado.get('club_desde', 'select_division'))


def _siguiente(estado: dict) -> None:
    i = PASOS.index(estado['menu_step'])
    if i == len(PASOS) - 1:
        fundar(estado)
    else:
        _ir(estado, PASOS[i + 1])


# ════════════════════════════════════════════════════════════ eventos
def render(screen, estado: dict, key_events: list, mouse, click) -> None:
    if not estado.get('club_nuevo'):
        entrar(estado)
    paso = estado.get('menu_step')
    if paso not in PASOS:
        paso = estado['menu_step'] = PASOS[0]
    for ev in key_events:
        if estado.get('menu_step') == paso:
            _tecla(estado, paso, ev)
    if click and estado.get('menu_step') == paso:
        _clic(estado, paso, click)
    paso = estado.get('menu_step')
    estado['texto_activo'] = paso == 'club_nombre' and bool(estado.get('club_campo'))
    if paso in PASOS:
        _pintar(screen, estado, paso, mouse)


def _tecla(estado: dict, paso: str, ev) -> None:
    campo = estado.get('club_campo') if paso == 'club_nombre' else None
    if ev.key == pygame.K_ESCAPE:
        if campo:
            estado['club_campo'] = None
        else:
            _volver(estado)
    elif paso == 'club_nombre' and ev.key == pygame.K_TAB:
        claves = [c[0] for c in CAMPOS]
        estado['club_campo'] = claves[(claves.index(campo) + 1) % len(claves)] if campo else claves[0]
    elif campo:
        _escribir(estado['club_nuevo'], estado, campo, ev)
    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):     # con el ratón movido, Enter es «Siguiente»
        _siguiente(estado)
    elif ev.key == pygame.K_f and paso != 'club_resumen':
        _ir(estado, 'club_resumen')
    elif ev.key == pygame.K_s:
        sorprender(estado)


def _escribir(b: dict, estado: dict, campo: str, ev) -> None:
    claves = [c[0] for c in CAMPOS]
    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        i = claves.index(campo) + 1
        estado['club_campo'] = claves[i] if i < len(claves) else None
        return
    maximo = next(c[2] for c in CAMPOS if c[0] == campo)
    antes = str(b.get(campo, ''))
    if ev.key == pygame.K_BACKSPACE:
        valor = antes[:-1]
    elif getattr(ev, 'unicode', '') and ev.unicode.isprintable() and len(antes) < maximo:
        valor = antes + ev.unicode
    else:
        return
    b[campo] = valor
    if campo not in b['escrito']:
        b['escrito'].append(campo)
    if campo == 'nombre' and 'corto' not in b['escrito']:
        b['corto'] = CP.corto_de(valor)


def _clic(estado: dict, paso: str, pos) -> None:
    b = estado['club_nuevo']
    for i, r in enumerate(rects_migas()):
        if r.collidepoint(pos):
            _ir(estado, PASOS[i])
            return
    if R_VOLVER.collidepoint(pos):
        _volver(estado)
    elif R_SIGUIENTE.collidepoint(pos):
        _siguiente(estado)
    elif R_YA.collidepoint(pos) and paso != 'club_resumen':
        _ir(estado, 'club_resumen')
    elif R_SORPRESA.collidepoint(pos) and paso in ('club_historia', 'club_nombre', 'club_escudo', 'club_rivales'):
        sorprender(estado)
    elif paso == 'club_historia':
        for clave, r in zip(CP.ORDEN_HISTORIAS, rects_historias()):
            if r.collidepoint(pos):
                if b['historia'] == clave:
                    _siguiente(estado)          # pulsar la que ya está elegida sigue adelante
                else:
                    CP.aplicar_historia(b, clave)
    elif paso == 'club_nombre':
        estado['club_campo'] = next((c[0] for i, c in enumerate(CAMPOS) if rect_campo(i).collidepoint(pos)), None)
        rng = random.Random()
        if rect_sortear_campo(2).collidepoint(pos):
            CP.sortear_ciudad(b, rng)
            if 'nombre' not in b['escrito']:
                CP.sortear_nombre(b, rng)
        elif rect_sortear_campo(3).collidepoint(pos):
            CP.sortear_estadio(b, rng)
    elif paso == 'club_escudo':
        _clic_escudo(estado, b, pos)
    elif paso == 'club_plaza':
        _clic_plaza(estado, b, pos)
    elif paso == 'club_rivales':
        _clic_rivales(estado, b, pos)
    elif paso == 'club_numeros':
        _clic_numeros(estado, b, pos)


def _clic_escudo(estado: dict, b: dict, pos) -> None:
    esc = b['identidad']['escudo']
    for clave, r in zip(escudos.SILUETAS, rects_siluetas()):
        if r.collidepoint(pos):
            esc[0] = clave
    for clave, r in zip(escudos.DIVISIONES, rects_repartos()):
        if r.collidepoint(pos):
            esc[1] = clave
    paginas = -(-len(MOTIVOS) // MOTIVOS_POR_PAGINA)
    pagina = estado.get('club_motivos', 0) % paginas
    if R_MOTIVOS_ANTES.collidepoint(pos) or R_MOTIVOS_DESPUES.collidepoint(pos):
        estado['club_motivos'] = (pagina + (1 if R_MOTIVOS_DESPUES.collidepoint(pos) else -1)) % paginas
    for clave, r in zip(MOTIVOS[pagina * MOTIVOS_POR_PAGINA:], rects_motivos()):
        if r.collidepoint(pos):
            esc[2] = clave
    for (clave, _n), r in zip(DETALLES, rects_detalles()):
        if r.collidepoint(pos):
            puestos = esc[3].split()
            if clave in puestos:
                puestos.remove(clave)
            else:
                if clave in _ARRIBA:
                    puestos = [p for p in puestos if p not in _ARRIBA]
                puestos.append(clave)
            esc[3] = ' '.join(puestos)
    for (clave, _n), r in zip(QUE_COLOR, rects_que_color()):
        if r.collidepoint(pos):
            estado['club_color'] = clave
    for color, r in zip(COLORES, rects_colores()):
        if r.collidepoint(pos):
            CP.fijar_color(b, estado.get('club_color', 'principal'), color)
    for diseno, r in zip(DISENOS, rects_disenos()):
        if r.collidepoint(pos):
            b['identidad']['diseno'] = diseno


def _clic_plaza(estado: dict, b: dict, pos) -> None:
    ligas = ligas_pais(estado)
    for liga, r in zip(ligas, rects_divisiones()):
        if r.collidepoint(pos) and not CP.fijar_division(b, liga.division):
            _avisar(estado, CP.motivo_pobre(CP.tipo_de(b)))
    liga = liga_plaza(estado)
    for eq, r in zip(liga.equipos, rects_plazas(len(liga.equipos))):
        if r.collidepoint(pos):
            b['reemplaza'] = eq.nombre
            b['rivales'] = [n for n in b['rivales'] if n != eq.nombre]


def _candidatos(estado: dict) -> list:
    """[(nombre, equipo, rect)] de los posibles rivales."""
    b = estado['club_nuevo']
    ligas = ligas_pais(estado)
    salida = []
    for k, liga in enumerate(ligas):
        equipos = [e for e in liga.equipos if e.nombre != b['reemplaza']]
        salida += [(e.nombre, e, r) for e, r in zip(equipos, rects_rivales(k, len(equipos), len(ligas)))]
    return salida


def _clic_rivales(estado: dict, b: dict, pos) -> None:
    liga_plaza(estado)
    rivales = b['rivales']
    for i, r in enumerate(rects_elegidos()[:len(rivales)]):
        if rect_quitar(i).collidepoint(pos):
            rivales.pop(i)
            return
        if r.collidepoint(pos):
            rivales.insert(0, rivales.pop(i))      # pasa a ser el clásico
            return
    for nombre, _e, r in _candidatos(estado):
        if r.collidepoint(pos):
            if nombre in rivales:
                rivales.remove(nombre)
            elif len(rivales) < CP.MAX_RIVALES:
                rivales.append(nombre)
            else:
                _avisar(estado, f"Ya van {CP.MAX_RIVALES}. Quita uno antes de buscar más pleito.")


def _clic_numeros(estado: dict, b: dict, pos) -> None:
    for i, parametro in enumerate(CP.PARAMETROS):
        for paso, r in zip((-1, 1), rect_control(i)):
            if r.collidepoint(pos):
                CP.fijar_parametro(b, parametro, b['params'][parametro] + paso)
    liga = liga_plaza(estado)
    opciones = CP.opciones_objetivo(liga.tipo, b['division'], len(liga.equipos))
    for (puesto, _t), r in zip(opciones, rects_metas(len(opciones))):
        if r.collidepoint(pos):
            b['objetivo'] = puesto


# ════════════════════════════════════════════════════════════ dibujo común
def _t(screen, texto, pos, px=18, estilo='texto', color=M.TINTA, ancla='midleft', ancho=None):
    return M.texto(screen, texto, pos, px, estilo, color, ancla, ancho, 14)


def _parrafo(screen, texto, x, y, ancho, px=18, estilo='texto', color=M.TINTA, maximo=3) -> int:
    lineas, px = M.lineas_que_caben(texto, ancho, px, estilo, maximo, 14)
    for linea in lineas:
        _t(screen, linea, (x, y), px, estilo, color)
        y += px + 6
    return y


COLOR_HISTORIA = {'magnate': (196, 36, 78), 'cantera': (112, 150, 34), 'tacano': (110, 74, 168), 'gigante': (200, 124, 40),
                  'barrio': (226, 88, 56), 'laboratorio': (14, 146, 164), 'personalizada': (36, 88, 196)}
CREMA, AMARILLO = (252, 246, 230), (255, 206, 58)


def _rgb(b: dict, clave: str) -> tuple:
    return identidad._rgb(b['identidad'][clave])


def tono_club(b: dict) -> tuple:
    """El color que viste estas pantallas: el principal del club; si es casi blanco o casi gris, el otro."""
    uno, dos = _rgb(b, 'principal'), _rgb(b, 'secundario')
    for c in (uno, dos):
        if max(c) - min(c) > 40:
            return c
    return (72, 78, 92)


def _tono(estado: dict, paso: str) -> tuple:
    b = estado['club_nuevo']
    return COLOR_HISTORIA[b['historia']] if paso == 'club_historia' else tono_club(b)


def _papel(screen, r, fondo=M.PAPEL) -> None:
    """Una hoja sobre la mesa de color: sombra dura y borde."""
    r = pygame.Rect(r)
    pygame.draw.rect(screen, M.TINTA, r.move(5, 6))
    pygame.draw.rect(screen, fondo, r)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _rayos(screen, r, b: dict, foco: tuple, cuantos: int = 22) -> None:
    """Rayos con los dos colores del club."""
    uno, dos = _rgb(b, 'principal'), _rgb(b, 'secundario')
    otro = D.mezcla(uno, dos, .38) if identidad.contraste(uno, dos) > 1.35 else D.oscuro(uno, .2)
    screen.blit(D.rayos(r.size, foco, uno, otro, cuantos), r)


def jugador_de(b: dict, ficha: dict, alto: int, n: int, pose: str, espejo: bool = False) -> pygame.Surface:
    """Un jugador de cuerpo entero con ese uniforme."""
    def crear():
        z = 2
        q = alto * z / 400
        c = F.Lienzo((round(320 * q), alto * z), (q, 0, 0, q, 160 * q, 246 * q))
        with D.con_piel():
            p = F.persona({'id': 7000 + n, 'nombre': f"Pelado {n}", 'dorsal': identidad.de(ficha)['dorsal'] if n % 2 else 7, 'pos': 'DEL'}, ficha)
            F.cuerpo(c, 0, 0, 1, p, pose, espejo=espejo, boca=2)
        return pygame.transform.smoothscale(c.s, (round(320 * alto / 400), alto))
    return M.capa(('figura del club', repr(sorted(ficha['identidad'].items(), key=str)), alto, n, pose, espejo), crear)


# Dónde están las caras en cada escena (x, y de 0 a 1), para las miniaturas
CARAS = {'magnate': (.48, .3), 'cantera': (.4, .42), 'tacano': (.46, .28), 'gigante': (.64, .34), 'barrio': (.5, .34),
         'laboratorio': (.42, .3), 'personalizada': (.5, .42)}


def imagen_historia(clave: str, w: int, h: int, foco: float = .5, cerca: float = 0) -> pygame.Surface:
    """La escena a color de esa historia en w × h. `foco`: qué alto queda a la vista (0 a 1); `cerca`: cuánto se acerca a las caras."""
    def crear():
        s = pygame.Surface((w, h))
        s.fill(COLOR_HISTORIA[clave])
        ruta = rutas.raiz_juego() / 'alpha_football' / 'assets' / 'fundaciones' / f'{clave}.jpg'
        try:
            img = pygame.image.load(str(ruta))
        except (pygame.error, OSError) as e:
            logger.warning(f"crear club: falta la imagen de {clave}: {e}")
            d = ilustracion(clave, min(w, h * 4 // 3))
            s.blit(d, d.get_rect(center=(w // 2, h // 2)))
            return s
        k = max(w / img.get_width(), h / img.get_height()) * (cerca or 1)
        g = pygame.transform.smoothscale(img, (math.ceil(img.get_width() * k), math.ceil(img.get_height() * k)))
        x, y = (w - g.get_width()) // 2, round((h - g.get_height()) * foco)
        if cerca:
            cx, cy = CARAS[clave]
            x, y = max(w - g.get_width(), min(0, round(w / 2 - cx * g.get_width()))), max(h - g.get_height(), min(0, round(h / 2 - cy * g.get_height())))
        s.blit(g, (x, y))
        return s
    return M.capa(('fundacion', clave, w, h, foco, cerca), crear)


def _cabecera(screen, estado: dict, paso: str, mouse) -> None:
    b, tono = estado['club_nuevo'], _tono(estado, paso)
    pygame.draw.rect(screen, M.TINTA, menu_pasos.R_CABECERA)
    pygame.draw.rect(screen, tono, (0, menu_pasos.R_CABECERA.bottom - 5, M.ANCHO, 5))
    i = PASOS.index(paso)
    _escudo(screen, b, (36, 34), 54, 2)
    _t(screen, "Tu club", (68, 36), 34, 'titulo', M.PAPEL, ancho=108)
    for k, (rotulo, r) in enumerate(zip(ROTULOS, rects_migas())):
        navegacion.registrar(r, rotulo, pestana='club', activa=k == i)      # LB / RB cambian de paso
        hecho = k < i
        fondo = M.PAPEL if k == i else D.oscuro(tono, .3) if hecho else M.GRIS if r.collidepoint(mouse) else M.TINTA
        M.tira(screen, r, fondo, 10, M.PAPEL if k <= i else M.GRIS)
        _t(screen, f"{k + 1}. {rotulo}", r.center, 18, 'negrita', M.TINTA if k == i else D.sobre(fondo), 'center', r.width - 26)


def _pie(screen, estado: dict, paso: str, mouse) -> None:
    ultimo = paso == 'club_resumen'
    M.boton(screen, R_VOLVER, "VOLVER", R_VOLVER.collidepoint(mouse))
    if paso in ('club_historia', 'club_nombre', 'club_escudo', 'club_rivales'):
        M.boton(screen, R_SORPRESA, "SORPRENDERME", R_SORPRESA.collidepoint(mouse))
    if not ultimo:
        M.boton(screen, R_YA, "FUNDAR YA", R_YA.collidepoint(mouse))
    i = PASOS.index(paso)
    M.boton(screen, R_SIGUIENTE, "FUNDAR EL CLUB" if ultimo else f"SIGUIENTE: {ROTULOS[i + 1].upper()}",
            R_SIGUIENTE.collidepoint(mouse), principal=True, px=22)
    navegacion.registrar(R_SIGUIENTE, principal=True)       # el foco arranca aquí: Enter, Enter, Enter


def _pintar(screen, estado: dict, paso: str, mouse) -> None:
    liga_plaza(estado)
    Z.mesa(screen, '', _tono(estado, paso))
    _cabecera(screen, estado, paso, mouse)
    _PINTORES[paso](screen, estado, mouse)
    _pie(screen, estado, paso, mouse)
    if 'menu_error' in estado:
        if pygame.time.get_ticks() - estado.get('menu_error_ticks', 0) > 3500:
            estado.pop('menu_error', None)
        else:
            M.aviso(screen, estado['menu_error'], (640, 626), malo=True)


def _franja(screen, r, titulo: str, alto: int = 54, px: int = 36, tono=M.TINTA) -> None:
    pygame.draw.rect(screen, tono, (r.x, r.y, r.width, alto))
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, alto), M.BORDE)
    _t(screen, titulo, (r.x + 16, r.y + alto // 2 + 2), px, 'titulo', D.sobre(tono), ancho=r.width - 32)


def _casilla(screen, r, elegida: bool, mouse) -> None:
    pygame.draw.rect(screen, M.TINTA if elegida else M.TONO if r.collidepoint(mouse) else M.PAPEL, r)
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, r, 3 if elegida else 2)


def _pips(screen, x: int, y: int, valor: int, total: int = 5, ancho: int = 26, color=M.TINTA, hueco=M.PAPEL,
          rango=None) -> None:
    """Cuadritos inclinados: cuánto hay de algo. `rango` marca lo que la historia deja elegir."""
    for k in range(total):
        r = pygame.Rect(x + k * (ancho + 5), y, ancho, 18)
        fuera = rango is not None and not rango[0] <= k + 1 <= rango[1]
        M.tira(screen, r, color if k < valor else M.PISTA if fuera else hueco, 6, color)


def _escudo(screen, b: dict, centro: tuple, alto: int, halo: int = 0) -> None:
    """El escudo del club; `halo`: filo de papel, para que se despegue de un fondo de color."""
    img = escudos.insignia(club_de_muestra(b), alto)
    if halo:
        filo = pygame.mask.from_surface(img, 90).to_surface(setcolor=M.PAPEL, unsetcolor=(0, 0, 0, 0))
        for i in range(16):
            a = i * math.pi / 8
            screen.blit(filo, filo.get_rect(center=(centro[0] + round(math.cos(a) * halo), centro[1] + round(math.sin(a) * halo))))
    screen.blit(img, img.get_rect(center=centro))


# ════════════════════════════════════════════════════════════ ilustraciones de las historias
def ilustracion(clave: str, ancho: int) -> pygame.Surface:
    """Dibujo de tinta sencillo de cada historia, sobre un lienzo de 200 × 150."""
    def crear():
        k = ancho * 3 / 200
        s = pygame.Surface((int(200 * k), int(150 * k)), pygame.SRCALPHA)
        T, P, R, G = M.TINTA, M.PAPEL, M.ROJO, M.TONO

        def p(*pts):
            return [(x * k, y * k) for x, y in pts]

        def poli(pts, color=P, borde=4):
            pygame.draw.polygon(s, color, p(*pts))
            if borde:
                pygame.draw.polygon(s, T, p(*pts), max(1, round(borde * k)))

        def circ(x, y, r, color=P, borde=4):
            pygame.draw.circle(s, color, (x * k, y * k), r * k)
            if borde:
                pygame.draw.circle(s, T, (x * k, y * k), r * k, max(1, round(borde * k)))

        def linea(a, b, grosor=4, color=T):
            pygame.draw.line(s, color, *p(a, b), max(1, round(grosor * k)))

        def caja(x, y, w, h, color=P, borde=4):
            poli(((x, y), (x + w, y), (x + w, y + h), (x, y + h)), color, borde)

        def pelota(x, y, r):
            circ(x, y, r)
            poli([(x + math.sin(i * 1.2566) * r * .42, y - math.cos(i * 1.2566) * r * .42) for i in range(5)], T, 0)
            for i in range(5):
                a = i * 1.2566
                linea((x + math.sin(a) * r * .42, y - math.cos(a) * r * .42),
                      (x + math.sin(a) * r * .95, y - math.cos(a) * r * .95), 2.5)

        def brillo(x, y, r):
            poli([(x, y - r), (x + r * .28, y - r * .28), (x + r, y), (x + r * .28, y + r * .28), (x, y + r),
                  (x - r * .28, y + r * .28), (x - r, y), (x - r * .28, y - r * .28)], R, 2)

        def pesos(x, y, t):
            f = M.fuente(int(t * k), 'titulo')
            img = f.render("$", True, T)
            s.blit(img, img.get_rect(center=(x * k, y * k)))

        if clave == 'magnate':            # sombrero de copa, bolsa de plata y monedas
            caja(38, 26, 56, 62, T)
            caja(20, 86, 92, 13, T)
            caja(38, 66, 56, 13, R, 0)
            poli(((118, 72), (166, 72), (186, 122), (170, 138), (114, 138), (98, 122)))
            poli(((126, 52), (142, 62), (158, 52), (152, 72), (132, 72)))
            linea((130, 72), (154, 72), 7)
            pesos(142, 108, 56)
            for x, y in ((40, 128), (66, 134), (54, 116)):
                circ(x, y, 13)
                pesos(x, y, 22)
            brillo(112, 24, 15)
            brillo(178, 46, 10)
        elif clave == 'cantera':          # una mata que crece de un guayo, y la pelota
            poli(((30, 140), (170, 140), (160, 122), (40, 122)), G)
            linea((86, 122), (86, 46), 7)
            poli(((86, 84), (56, 80), (40, 56), (68, 56), (86, 74)), G)
            poli(((86, 64), (112, 60), (132, 32), (100, 34), (86, 52)), G)
            poli(((86, 48), (74, 32), (86, 14), (98, 32)), R)
            pelota(142, 98, 25)
            linea((180, 78), (192, 72), 4)
            linea((182, 94), (196, 94), 4)
        elif clave == 'tacano':           # la alcancía con candado
            circ(98, 84, 52)
            circ(148, 82, 20, G)
            circ(142, 82, 3, T, 0)
            circ(155, 82, 3, T, 0)
            poli(((70, 44), (62, 16), (94, 34)))
            circ(120, 62, 5, T, 0)
            caja(78, 34, 34, 8, T, 0)
            for x in (64, 118):
                caja(x, 126, 16, 18, T, 0)
            linea((46, 80), (26, 68), 4)
            linea((26, 68), (34, 58), 4)
            pygame.draw.arc(s, T, pygame.Rect(72 * k, 70 * k, 30 * k, 40 * k), 0, math.pi, round(6 * k))
            caja(66, 90, 42, 32, R)
            circ(87, 102, 5, T, 0)
            linea((87, 104), (87, 114), 5)
            circ(176, 30, 13)
            pesos(176, 30, 22)
        elif clave == 'gigante':          # la copa con telaraña, roncando
            poli(((56, 32), (132, 32), (122, 78), (106, 92), (82, 92), (66, 78)))
            pygame.draw.arc(s, T, pygame.Rect(34 * k, 36 * k, 40 * k, 38 * k), 1.2, 4.9, round(6 * k))
            pygame.draw.arc(s, T, pygame.Rect(114 * k, 36 * k, 40 * k, 38 * k), -1.8, 1.9, round(6 * k))
            caja(86, 92, 16, 22, G)
            caja(64, 114, 60, 14, T)
            caja(54, 128, 80, 12, T)
            for a in (8, 30, 52, 74):
                linea((2, 6), (2 + 70 * math.cos(math.radians(a)), 6 + 70 * math.sin(math.radians(a))), 1.6)
            for r in (22, 40, 58):
                pygame.draw.arc(s, T, pygame.Rect((2 - r) * k, (6 - r) * k, 2 * r * k, 2 * r * k), -1.35, 0,
                                max(1, round(1.6 * k)))
            for x, y, t in ((138, 56, 24), (156, 34, 32), (178, 10, 40)):
                f = M.fuente(int(t * k), 'titulo')
                img = f.render("Z", True, R)
                s.blit(img, img.get_rect(center=(x * k, y * k + 8 * k)))
        elif clave == 'barrio':           # las casas, el banderín y la pelota en la calle
            linea((6, 134), (194, 134), 5)
            for x, y, w, color in ((14, 74, 44, P), (60, 56, 50, G), (114, 82, 40, P)):
                caja(x, y, w, 134 - y, color)
                poli(((x - 6, y), (x + w / 2, y - 28), (x + w + 6, y)), T)
                caja(x + w / 2 - 8, 108, 16, 26, T, 0)
                caja(x + 7, y + 10, 12, 12)
            linea((172, 134), (172, 30), 4)
            poli(((172, 30), (198, 40), (172, 54)), R)
            pelota(152, 120, 14)
        elif clave == 'laboratorio':      # el matraz con la pelota y la curva que sube
            poli(((52, 22), (80, 22), (80, 58), (114, 126), (104, 138), (28, 138), (18, 126), (52, 58)))
            poli(((38, 98), (94, 98), (108, 126), (100, 134), (32, 134), (24, 126)), G, 0)
            caja(46, 14, 40, 12, T, 0)
            pelota(66, 110, 19)
            for x, y, r in ((60, 78, 5), (72, 64, 3.5), (64, 46, 4)):
                circ(x, y, r, P, 2.5)
            linea((126, 30), (126, 134), 4)
            linea((126, 134), (194, 134), 4)
            puntos = ((130, 118), (146, 98), (158, 106), (174, 66), (190, 40))
            for a, b in zip(puntos, puntos[1:]):
                linea(a, b, 5, R)
            for x, y in puntos:
                circ(x, y, 4, T, 0)
        else:                             # el escudo en blanco y el lápiz
            poli(((34, 22), (64, 26), (92, 16), (120, 26), (150, 22), (148, 78), (130, 116), (92, 140), (54, 116),
                  (36, 78)))
            f = M.fuente(int(82 * k), 'titulo')
            img = f.render("?", True, T)
            s.blit(img, img.get_rect(center=(92 * k, 78 * k)))
            poli(((166, 14), (188, 30), (134, 108), (112, 122), (112, 96)), P)
            poli(((112, 96), (134, 108), (112, 122)), T)
            poli(((150, 37), (172, 53), (188, 30), (166, 14)), R)
        return pygame.transform.smoothscale(s, (ancho, ancho * 3 // 4))
    return M.capa(('club_historia', clave, ancho), crear)


# ════════════════════════════════════════════════════════════ paso 1: historia
def _pintar_historia(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    for clave, r in zip(CP.ORDEN_HISTORIAS, rects_historias()):
        h, elegida, tono = CP.HISTORIAS[clave], clave == b['historia'], COLOR_HISTORIA[clave]
        navegacion.registrar(r, h['nombre'], principal=elegida)
        fondo = tono if elegida else D.claro(tono, .86) if r.collidepoint(mouse) else M.PAPEL
        pygame.draw.rect(screen, M.TINTA, r.move(4, 5))
        pygame.draw.rect(screen, fondo, r)
        screen.blit(D.recortada(imagen_historia(clave, 176, r.height, cerca=1.7), [(0, 0), (175, 0), (152, r.height - 1), (0, r.height - 1)], 0), r)
        pygame.draw.line(screen, M.TINTA, (r.x + 175, r.y), (r.x + 152, r.bottom - 1), 4)
        pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
        if elegida:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(-6, -6), 3)
        letra = D.sobre(fondo)
        _t(screen, h['nombre'], (r.x + 190, r.y + 26), 32, 'titulo', letra, ancho=r.width - 202)
        _t(screen, h['lema'], (r.x + 190, r.y + 53), 18, 'texto', letra, ancho=r.width - 202)

    h, r, tono = CP.HISTORIAS[b['historia']], R_HISTORIA, COLOR_HISTORIA[b['historia']]
    _papel(screen, r)
    zona = pygame.Rect(r.x + 3, r.y + 3, r.width - 6, 268)
    screen.blit(imagen_historia(b['historia'], *zona.size, .35), zona)
    pygame.draw.line(screen, M.TINTA, (r.x, zona.bottom), (r.right - 1, zona.bottom), 4)
    ancho = min(r.width - 40, M.fuente(46, 'titulo').size(h['nombre'])[0] + 56)
    banda = pygame.Rect(r.x + 14, zona.bottom - 50, ancho, 58)
    M.tira(screen, banda.move(4, 5), M.TINTA, 16)
    M.tira(screen, banda, tono, 16, M.TINTA)
    _t(screen, h['nombre'], banda.center, 46, 'titulo', D.sobre(tono), 'center', ancho - 40)
    y = _parrafo(screen, h['texto'], r.x + 18, zona.bottom + 28, r.width - 36, 20, maximo=2) + 2
    for punto in h['puntos']:
        pygame.draw.polygon(screen, tono, [(r.x + 18, y - 6), (r.x + 30, y), (r.x + 18, y + 6)])
        _t(screen, punto, (r.x + 40, y), 18, 'negrita', ancho=r.width - 58)
        y += 26
    pygame.draw.line(screen, M.TINTA, (r.x + 18, y - 4), (r.right - 18, y - 4), 2)
    for k, parametro in enumerate(('dinero', 'calidad', 'cantera', 'hinchada')):
        x, yy = r.x + 18 + (k % 2) * 300, y + 14 + (k // 2) * 28
        _t(screen, CP.NOMBRE_PARAMETRO[parametro], (x, yy), 17, 'negrita')
        _pips(screen, x + 90, yy - 9, b['params'][parametro], color=D.legible(tono))
    plaza = "en 1ª o en 2ª" if len(CP.divisiones_de(CP.tipo_de(b), b['params'])) == 2 else \
        ("solo en la última división" if CP.es_pobre(b['params']) else "en la única división")
    _t(screen, f"Empieza {plaza}.", (r.x + 18, r.bottom - 42), 18, 'negrita', D.legible(tono), ancho=r.width - 36)
    _t(screen, f"Patrocinan: {CP.PATROCINIO_TXT[h['patrocinio']]}.", (r.x + 18, r.bottom - 18), 17, color=M.GRIS,
       ancho=r.width - 36)


# ════════════════════════════════════════════════════════════ paso 2: nombre
def _pintar_nombre(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    _papel(screen, (8, 84, 640, 558))
    for i, (clave, rotulo, maximo) in enumerate(CAMPOS):
        r = rect_campo(i)
        _t(screen, rotulo, (r.x, r.y - 18), 19, 'negrita')
        _t(screen, f"{len(str(b.get(clave, '')))}/{maximo}", (rect_campo(0).right, r.y - 18), 15, color=M.GRIS, ancla='midright')
        activo = estado.get('club_campo') == clave
        M.campo(screen, r, b.get(clave, ''), activo, f"Escribe: {rotulo.lower()}…")
        navegacion.registrar(r, al_enfocar=lambda: estado.update(club_campo=None))    # al irse con las flechas
        if i >= 2:
            s = rect_sortear_campo(i)
            M.boton(screen, s, "Sortear", s.collidepoint(mouse))
    _t(screen, "Clic o Enter para escribir · Tab pasa al siguiente campo.", (20, 530), 17, color=M.GRIS, ancho=620)
    motivo = CP.validar(b)
    aviso = pygame.Rect(20, 556, 612, 40)
    pygame.draw.rect(screen, Z.BAJA if motivo else Z.SUBE, aviso)
    pygame.draw.rect(screen, M.TINTA, aviso, M.BORDE)
    _t(screen, motivo or "Nombre libre: nadie más se llama así.", (aviso.x + 14, aviso.centery + 1), 19, 'negrita', M.PAPEL, ancho=584)

    r, tono = R_PREVIA, tono_club(b)
    _papel(screen, r)
    zona = pygame.Rect(r.x + 3, r.y + 3, r.width - 6, 318)
    _rayos(screen, zona, b, (zona.width // 2, 160))
    _escudo(screen, b, (zona.centerx, zona.y + 156), 256, 7)
    banda = pygame.Rect(r.x, zona.bottom - 4, r.width, 84)
    pygame.draw.rect(screen, M.TINTA, banda)
    _t(screen, b['nombre'] or "Sin nombre", (r.centerx, banda.centery + 3), 58, 'titulo', M.PAPEL, 'center', r.width - 32)
    letrero = pygame.Rect(r.x + 60, banda.bottom + 16, r.width - 120, 44)       # el letrero del estadio
    M.tira(screen, letrero, tono, 12, M.TINTA)
    _t(screen, f"{b['estadio']}, {b['ciudad']}", letrero.center, 22, 'negrita', D.sobre(tono), 'center', letrero.width - 44)
    fila = pygame.Rect(r.x + 60, letrero.bottom + 14, r.width - 120, 56)        # y su primera fila en la tabla
    pygame.draw.rect(screen, M.TINTA, fila)
    pygame.draw.rect(screen, tono, (fila.x, fila.y, 48, fila.height))
    _t(screen, "1", (fila.x + 24, fila.centery + 1), 32, 'titulo', D.sobre(tono), 'center')
    img = camiseta.insignia(club_de_muestra(b), 40)
    screen.blit(img, img.get_rect(center=(fila.x + 80, fila.centery)))
    _t(screen, b['corto'] or "—", (fila.x + 112, fila.centery + 1), 26, 'titulo', M.PAPEL, ancho=fila.width - 210)
    _t(screen, "0 pts", (fila.right - 16, fila.centery + 1), 24, 'titulo', AMARILLO, 'midright')


# ════════════════════════════════════════════════════════════ paso 3: escudo y uniforme
def _muestra(b: dict, escudo: list) -> dict:
    return {'nombre': b['nombre'], 'identidad': dict(b['identidad'], escudo=escudo)}


def _pintar_escudo(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    silueta, reparto, motivo, detalles = b['identidad']['escudo']
    _papel(screen, (8, 82, 816, 564))

    def celda(r, elegida, escudo, nombre, alto=40):
        navegacion.registrar(r, nombre)
        _casilla(screen, r, elegida, mouse)
        if elegida:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(-6, -6))
        img = escudos.insignia(_muestra(b, escudo), alto)
        screen.blit(img, img.get_rect(center=r.center))

    _t(screen, "Silueta", (20, 100), 18, 'negrita')
    for clave, r in zip(escudos.SILUETAS, rects_siluetas()):
        celda(r, clave == silueta, [clave, reparto, 'ninguno', ''], clave)
    _t(screen, "Reparto", (20, 226), 18, 'negrita')
    for clave, r in zip(escudos.DIVISIONES, rects_repartos()):
        celda(r, clave == reparto, [silueta, clave, 'ninguno', ''], clave, 40)

    paginas = -(-len(MOTIVOS) // MOTIVOS_POR_PAGINA)
    pagina = estado.get('club_motivos', 0) % paginas
    _t(screen, "Motivo", (20, 306), 18, 'negrita')
    M.boton(screen, R_MOTIVOS_ANTES, "◀", R_MOTIVOS_ANTES.collidepoint(mouse), px=16)
    _t(screen, f"{pagina + 1}/{paginas}", (749, 305), 16, ancla='center')
    M.boton(screen, R_MOTIVOS_DESPUES, "▶", R_MOTIVOS_DESPUES.collidepoint(mouse), px=16)
    for clave, r in zip(MOTIVOS[pagina * MOTIVOS_POR_PAGINA:], rects_motivos()):
        celda(r, clave == motivo, [silueta, 'liso', clave, ''], clave, 44)

    puestos = detalles.split()
    for (clave, nombre), r in zip(DETALLES, rects_detalles()):
        M.boton(screen, r, nombre, r.collidepoint(mouse), marcado=clave in puestos, px=17)

    que = estado.get('club_color', 'principal')
    for (clave, nombre), r in zip(QUE_COLOR, rects_que_color()):
        M.boton(screen, r, nombre, r.collidepoint(mouse), marcado=clave == que, px=17)
    actual = b['identidad']['alterna'][0] if que == 'alterna' else b['identidad'][que]
    for color, r in zip(COLORES, rects_colores()):
        navegacion.registrar(r, color)
        pygame.draw.rect(screen, identidad._rgb(color), r)
        pygame.draw.rect(screen, M.TINTA, r, 2)
        if color == actual:
            pygame.draw.rect(screen, M.ROJO, r.inflate(8, 8), 3)

    _t(screen, "Camiseta", (20, 556), 17, 'negrita')
    for diseno, r in zip(DISENOS, rects_disenos()):
        navegacion.registrar(r, diseno)
        elegida = diseno == b['identidad']['diseno']
        _casilla(screen, r, elegida, mouse)
        if elegida:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(-6, -6))
        camiseta.dibujar(screen, {'nombre': b['nombre'], 'identidad': dict(b['identidad'], diseno=diseno)},
                         r.center, 60)

    r, tono = R_VISTA, tono_club(b)
    _papel(screen, r)
    zona = pygame.Rect(r.x + 3, r.y + 3, r.width - 6, 252)
    _rayos(screen, zona, b, (zona.width // 2, 124))
    _escudo(screen, b, (zona.centerx, zona.y + 122), 214, 6)
    pygame.draw.rect(screen, M.TINTA, (r.x, zona.bottom, r.width, 46))
    _t(screen, b['nombre'], (r.centerx, zona.bottom + 25), 34, 'titulo', M.PAPEL, 'center', r.width - 24)
    piso = pygame.Rect(r.x + 3, zona.bottom + 46, r.width - 6, r.bottom - zona.bottom - 49)
    pygame.draw.rect(screen, D.claro(tono, .72), piso)
    M.trama(screen, piso, paso=12, radio=2, color=(*D.claro(tono, .4), 255))
    pygame.draw.rect(screen, (92, 168, 92), (piso.x, piso.bottom - 46, piso.width, 46))
    pygame.draw.line(screen, M.TINTA, (piso.x, piso.bottom - 46), (piso.right - 1, piso.bottom - 46), 3)
    alterna = dict(club_de_muestra(b)['identidad'], principal=b['identidad']['alterna'][0],
                   secundario=b['identidad']['alterna'][1], diseno='liso')
    for x, nombre, club, n, pose in ((r.x + r.width // 4 + 6, "Titular", club_de_muestra(b), 1, 'jarra'),
                                     (r.right - r.width // 4 - 6, "Alterna", {'nombre': b['nombre'], 'identidad': alterna}, 3, 'cruzado')):
        img = jugador_de(b, club, piso.height - 6, n, pose, n == 3)
        screen.blit(img, img.get_rect(midbottom=(x, piso.bottom - 4)))
        M.etiqueta(screen, nombre, (x, r.bottom - 8), 17, M.TINTA, 'midbottom')


# ════════════════════════════════════════════════════════════ paso 4: plaza
def _pintar_plaza(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    ligas, liga = ligas_pais(estado), liga_plaza(estado)
    _papel(screen, (8, 82, 448, 564))
    _papel(screen, (464, 82, 808, 564))
    permitidas = CP.divisiones_de(CP.tipo_de(b), b['params'])
    textos = {1: "La élite: más plata, más cámaras y menos paciencia.",
              2: "Canchas feas, sueños grandes y dos plazas para subir."}
    for l, r in zip(ligas, rects_divisiones()):
        d = l.division
        abierta, elegida = d in permitidas, d == b['division']
        navegacion.registrar(r, f"{d}ª división")
        metal = (232, 172, 30) if d == 1 else (74, 128, 178)
        fondo = metal if elegida else M.PAPEL if abierta else M.TONO
        pygame.draw.rect(screen, fondo, r)
        if elegida:
            M.trama(screen, (r.right - 140, r.y, 140, r.height), paso=10, radio=2, color=(*D.oscuro(metal, .3), 200))
        else:
            pygame.draw.rect(screen, metal if abierta else M.GRIS_CLARO, (r.x, r.y, 10, r.height))
        pygame.draw.rect(screen, M.TINTA, r, 5 if elegida else M.BORDE)
        color = D.sobre(fondo) if abierta else M.APAGADO
        _t(screen, f"{d}ª división", (r.x + 24, r.y + 36), 46, 'titulo', color)
        if not abierta:
            M.etiqueta(screen, "Cerrada", (r.right - 14, r.y + 18), 17, M.ROJO, 'topright')
        elif elegida:
            M.etiqueta(screen, "Aquí empiezas", (r.right - 14, r.y + 18), 17, M.TINTA, 'topright')
        _t(screen, l.nombre, (r.x + 24, r.y + 78), 19, 'negrita', color, ancho=r.width - 40)
        _t(screen, textos[d] if len(ligas) > 1 else "La única división del país.", (r.x + 24, r.y + 106), 16,
           color=color, ancho=r.width - 40)
    y = 392 if len(ligas) > 1 else 252
    if CP.es_pobre(b['params']):
        y = _parrafo(screen, CP.motivo_pobre(CP.tipo_de(b)), 20, y, 430, 19, 'negrita', M.ROJO, 3) + 10
    pygame.draw.line(screen, M.TINTA, (20, y), (444, y), 2)
    _t(screen, "Se va del mapa", (20, y + 22), 18, 'negrita', M.ROJO)
    _t(screen, b['reemplaza'], (20, y + 54), 34, 'titulo', ancho=274)
    viejo = next((e for e in liga.equipos if e.nombre == b['reemplaza']), None)
    if viejo is not None:                                    # sale uno, entra el tuyo
        img = pygame.transform.grayscale(camiseta.insignia(viejo, 52))
        screen.blit(img, img.get_rect(center=(330, y + 42)))
        pygame.draw.line(screen, M.ROJO, (308, y + 64), (352, y + 20), 6)
        pygame.draw.polygon(screen, M.TINTA, [(362, y + 34), (376, y + 34), (376, y + 26), (390, y + 42), (376, y + 58), (376, y + 50), (362, y + 50)])
        _escudo(screen, b, (420, y + 42), 56)
    y = _parrafo(screen, "Sus jugadores se reparten entre los clubes del país, cada uno al de su nivel. "
                         "Tú entras con tu propia plantilla.", 20, y + 92, 424, 17, color=M.GRIS, maximo=3)
    media = CP.media_objetivo(liga.equipos, b['params']['calidad'], liga.tipo)
    _t(screen, f"Tu plantel: media {media}, el {CP.puesto_previsto(b, liga)}º de {len(liga.equipos)}.", (20, y + 12),
       20, 'negrita', ancho=430)

    _t(screen, "¿A quién le quitas la plaza?", (476, 106), 24, 'titulo')
    for eq, r in zip(liga.equipos, rects_plazas(len(liga.equipos))):
        elegido = eq.nombre == b['reemplaza']
        navegacion.registrar(r, eq.nombre)
        _casilla(screen, r, elegido, mouse)
        pygame.draw.rect(screen, identidad.de(eq)['principal'], (r.x + 3, r.y + 3, 12, r.height - 6))
        screen.blit(camiseta.insignia(eq, 52), (r.x + 22, r.y + 13))
        color, segundo = (M.PAPEL, M.GRIS_CLARO) if elegido else (M.TINTA, M.GRIS)
        hueco = 78 if elegido else 0
        _t(screen, eq.nombre, (r.x + 84, r.y + 27), 28, 'titulo', color, ancho=r.width - 94 - hueco)
        _t(screen, f"Media {eq.ovr_promedio} · {eq.ciudad}", (r.x + 84, r.y + 56), 17, color=segundo, ancho=r.width - 94 - hueco)
        if elegido:
            M.etiqueta(screen, "Se va", (r.right - 12, r.centery), 18, M.ROJO, 'midright')


# ════════════════════════════════════════════════════════════ paso 5: rivales
def _pintar_rivales(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    ligas = ligas_pais(estado)
    rivales, tono = b['rivales'], tono_club(b)
    _papel(screen, (8, 82, 832, 564))
    for k, liga in enumerate(ligas):
        _t(screen, f"{liga.division}ª división" if len(ligas) > 1 else "Los de tu liga", (20 + k * 410, 106), 20,
           'negrita')
    una = len(ligas) == 1
    for nombre, eq, r in _candidatos(estado):
        elegido = nombre in rivales
        navegacion.registrar(r, nombre)
        _casilla(screen, r, elegido, mouse)
        pygame.draw.rect(screen, identidad.de(eq)['principal'], (r.x + 3, r.y + 3, 8, r.height - 6))
        screen.blit(camiseta.insignia(eq, 52 if una else 32), (r.x + 16, r.centery - (26 if una else 16)))
        x = r.x + (80 if una else 56)
        marca = ("CLÁSICO" if rivales.index(nombre) == 0 else "RIVAL") if elegido else ''
        if marca:
            M.etiqueta(screen, marca, (r.right - 8, r.centery), 15, M.ROJO, 'midright')
        _t(screen, nombre, (x, r.centery), 26 if una else 19, 'titulo' if una else 'negrita',
           M.PAPEL if elegido else M.TINTA, ancho=r.right - x - (86 if marca else 10))

    M.tira(screen, (852, 88, 412, 34), M.TINTA, 10, M.PAPEL)
    _t(screen, f"Tus enemigos (hasta {CP.MAX_RIVALES})", (1058, 106), 22, 'titulo', M.PAPEL, 'center')
    equipos = {e.nombre: e for l in ligas for e in l.equipos}
    rotulos = ("El clásico", "Rival número dos", "Rival número tres")
    for i, r in enumerate(rects_elegidos()):
        pygame.draw.rect(screen, M.TINTA, r.move(5, 6))
        lado = [(r.x, r.y), (r.x + 124, r.y), (r.x + 92, r.bottom - 1), (r.x, r.bottom - 1)]     # tu mitad del cartel
        if i < len(rivales):
            navegacion.registrar(r, f"Hacer clásico: {rivales[i]}")
            rival = equipos[rivales[i]]
            suyo = identidad.de(rival)['principal']
            letra = D.sobre(suyo)
            pygame.draw.rect(screen, suyo, r)
            M.trama(screen, (r.x + 124, r.y, r.width - 124, r.height), paso=11, radio=1.8, color=(*D.oscuro(suyo, .22), 255))
            pygame.draw.polygon(screen, tono, lado)
            pygame.draw.line(screen, M.PAPEL, lado[1], lado[2], 6)
            pygame.draw.rect(screen, M.TINTA, r, 6 if i == 0 else M.BORDE)
            _escudo(screen, b, (r.x + 44, r.centery), 66, 3)
            M.etiqueta(screen, rotulos[i], (r.right - 10, r.y + 10), 17, M.ROJO if i == 0 else M.TINTA, 'topright')
            img = camiseta.insignia(rival, 58)
            screen.blit(img, img.get_rect(center=(r.x + 170, r.y + 58)))
            medio = (r.x + 107, r.centery)
            pygame.draw.polygon(screen, M.TINTA, [(medio[0], medio[1] - 27), (medio[0] + 27, medio[1]), (medio[0], medio[1] + 27), (medio[0] - 27, medio[1])])
            _t(screen, "VS", (medio[0], medio[1] + 1), 25, 'titulo', AMARILLO, 'center')
            _t(screen, rivales[i], (r.x + 204, r.y + 58), 28, 'titulo', letra, ancho=r.width - 216)
            q = rect_quitar(i)
            M.boton(screen, q, "Quitar", q.collidepoint(mouse), px=17)
            if i:
                _t(screen, "Pulsa: que sea el clásico", (r.x + 122, q.centery + 2), 16, 'negrita', color=letra, ancho=q.x - r.x - 130)
        else:
            pygame.draw.rect(screen, M.TONO, r)
            pygame.draw.polygon(screen, D.mezcla(tono, M.TONO, .5), lado)
            pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
            _t(screen, rotulos[i], (r.x + 256, r.centery - 14), 26, 'titulo', M.GRIS, 'center', r.width - 160)
            _t(screen, "Elige un club de la lista.", (r.x + 256, r.centery + 18), 17, color=M.GRIS, ancla='center')
    nota = pygame.Rect(856, 554, 404, 88)
    pygame.draw.rect(screen, M.TINTA, nota)
    _parrafo(screen, "Contra ellos el partido es clásico: entrada propia, más patadas y la prensa encima.", nota.x + 14,
             nota.y + 22, nota.width - 28, 18, color=M.PAPEL, maximo=3)


# ════════════════════════════════════════════════════════════ paso 6: números
def _dinero(v: int) -> str:
    return f"${v / 1_000_000:.1f}M"


def _escalon(b: dict) -> str:
    return crecimiento.texto(SimpleNamespace(estrellas=CP.estrellas_de(b['params'])))


def _pintar_numeros(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    liga, tono = liga_plaza(estado), tono_club(b)
    _papel(screen, (8, 82, 764, 456))
    for i, parametro in enumerate(CP.PARAMETROS):
        antes, despues = rect_control(i)
        if i % 2:
            pygame.draw.rect(screen, D.claro(tono, .88), (11, antes.y - 12, 758, 72))
        valor, (lo, hi) = b['params'][parametro], CP.limites(b, parametro)
        total = len(CP.NIVELES[parametro])
        _t(screen, CP.NOMBRE_PARAMETRO[parametro], (20, antes.y + 16), 32, 'titulo')
        _t(screen, "fijo en esta historia" if lo == hi else f"de {lo} a {hi}", (20, antes.y + 42), 15, color=M.GRIS,
           ancho=170)
        M.boton(screen, antes, "◀", antes.collidepoint(mouse), activo=valor > lo)
        M.boton(screen, despues, "▶", despues.collidepoint(mouse), activo=valor < hi)
        ancho = (232 - (total - 1) * 5) // total
        _pips(screen, antes.right + 8, antes.centery - 9, valor, total, ancho, D.legible(tono), rango=(lo, hi))
        _t(screen, CP.NIVELES[parametro][valor - 1], (556, antes.centery), 20, 'negrita', ancho=216)

    caja = pygame.Rect(8, 548, 764, 96)
    pygame.draw.rect(screen, M.TINTA, caja)
    media = CP.media_objetivo(liga.equipos, b['params']['calidad'], liga.tipo)
    datos = (("Caja de arranque", _dinero(CP.saldo_inicial(liga.tipo, b['division'], b['params']['dinero']))),
             ("Media del plantel", f"{media} ({CP.puesto_previsto(b, liga)}º)"),
             ("Juega en", f"{b['division']}ª división"))
    datos += (("Tamaño del club", _escalon(b)),)
    for k, (rotulo, valor) in enumerate(datos):
        x = caja.x + 16 + k * 188
        _t(screen, rotulo, (x, caja.y + 18), 17, color=M.PAPEL)
        _t(screen, valor, (x, caja.y + 48), 36, 'titulo', AMARILLO, ancho=176)
    nivel = CP.nivel_patrocinio({'historia': b['historia'], 'params': b['params']})
    pie = CP.motivo_pobre(CP.tipo_de(b)) if CP.es_pobre(b['params']) else f"Patrocinan: {CP.PATROCINIO_TXT[nivel]}."
    _t(screen, pie, (caja.x + 16, caja.y + 80), 16, 'negrita', M.ROJO_CLARO if CP.es_pobre(b['params']) else M.PAPEL,
       ancho=caja.width - 32)

    r = pygame.Rect(784, 82, 476, 562)
    _papel(screen, r)
    _franja(screen, r, "La directiva pide", tono=tono)
    opciones = CP.opciones_objetivo(liga.tipo, b['division'], len(liga.equipos))
    meta, propuesta = CP.objetivo_de(b, liga), CP.objetivo_sugerido(b, liga)
    for (puesto, texto), q in zip(opciones, rects_metas(len(opciones))):
        M.boton(screen, q, texto, q.collidepoint(mouse), marcado=puesto == meta, px=19)
        if puesto == propuesta:
            pygame.draw.polygon(screen, M.ROJO, [(q.x - 2, q.centery - 9), (q.x + 10, q.centery),
                                                 (q.x - 2, q.centery + 9)])
    y = 160 + len(opciones) * 54 + 12
    _t(screen, "La marca roja es lo que propone la historia.", (r.x + 16, y), 16, color=M.GRIS, ancho=r.width - 32)
    aviso = CP.aviso_objetivo(b, liga)
    if aviso:
        _parrafo(screen, aviso, r.x + 16, y + 36, r.width - 32, 20, 'negrita', M.ROJO, 3)
    else:
        _parrafo(screen, "Con esta plantilla la meta se puede cumplir. Se puede, no que se vaya a cumplir.",
                 r.x + 16, y + 36, r.width - 32, 18, maximo=3)


# ════════════════════════════════════════════════════════════ paso 7: resumen
def _pintar_resumen(screen, estado: dict, mouse) -> None:
    b = estado['club_nuevo']
    liga = liga_plaza(estado)
    h = CP.HISTORIAS[b['historia']]

    tono = tono_club(b)
    cartel = pygame.Rect(20, 84, 524, 560)
    _papel(screen, cartel)
    zona = pygame.Rect(cartel.x + 3, cartel.y + 3, cartel.width - 6, 334)
    _rayos(screen, zona, b, (zona.width // 2, 140), 26)
    screen.set_clip(zona)
    for x, n, pose in ((zona.x + 88, 1, 'jarra'), (zona.right - 88, 5, 'cruzado')):
        img = jugador_de(b, club_de_muestra(b), 410, n, pose, n == 5)
        screen.blit(img, img.get_rect(midtop=(x, zona.y + 30)))
    screen.set_clip(None)
    _escudo(screen, b, (zona.centerx, zona.y + 156), 226, 7)
    y = zona.bottom - 8
    pygame.draw.rect(screen, M.TINTA, (cartel.x, y, cartel.width, 96))
    _t(screen, b['nombre'], (cartel.centerx, y + 34), 54, 'titulo', M.PAPEL, 'center', cartel.width - 28)
    _t(screen, f"{b['ciudad']} · {b['estadio']}", (cartel.centerx, y + 74), 20, 'negrita', AMARILLO, 'center', cartel.width - 28)
    foto = pygame.Rect(cartel.x + 3, y + 96, 214, cartel.bottom - y - 99)
    pygame.draw.rect(screen, M.PAPEL, (cartel.x + 3, foto.y, cartel.width - 6, foto.height))
    screen.blit(imagen_historia(b['historia'], *foto.size), foto)
    pygame.draw.line(screen, M.TINTA, (foto.right, foto.y), (foto.right, foto.bottom), 4)
    _t(screen, h['nombre'], (foto.right + 20, foto.y + 34), 32, 'titulo', D.legible(COLOR_HISTORIA[b['historia']]), ancho=274)
    _parrafo(screen, h['lema'], foto.right + 20, foto.y + 68, 270, 19, maximo=3)

    r = pygame.Rect(564, 84, 696, 560)
    _papel(screen, r, CREMA)
    _franja(screen, r, "Acta de fundación", tono=tono)
    plantilla = plantilla_de_muestra(estado)
    figura = max(plantilla, key=lambda j: j.overall)
    media = sum(j.overall for j in plantilla) // len(plantilla)
    edad = sum(j.edad for j in plantilla) / len(plantilla)
    rivales = b['rivales']
    nivel = CP.nivel_patrocinio({'historia': b['historia'], 'params': b['params']})
    meta = dict(CP.opciones_objetivo(liga.tipo, b['division'], len(liga.equipos)))[CP.objetivo_de(b, liga)]
    filas = (("Plaza", f"{b['division']}ª división, en lugar de {b['reemplaza']}"),
             ("El clásico", rivales[0] if rivales else "Nadie, por ahora"),
             ("Más pique", ", ".join(rivales[1:]) or "Sin más enemigos"),
             ("Tamaño", f"Club {_escalon(b).lower()}, con {_dinero(CP.saldo_inicial(liga.tipo, b['division'], b['params']['dinero']))} en caja"),
             ("Plantel", f"{len(plantilla)} jugadores · media {media} ({CP.puesto_previsto(b, liga)}º) · "
                         f"{edad:.0f} años"),
             ("La figura", f"{figura.nombre_completo}, {figura.puesto or figura.posicion} · media {figura.overall}"),
             ("Cantera", CP.NIVELES['cantera'][b['params']['cantera'] - 1]),
             ("Hinchada", CP.NIVELES['hinchada'][b['params']['hinchada'] - 1]),
             ("Directiva", CP.NIVELES['exigencia'][b['params']['exigencia'] - 1]),
             ("La meta", meta),
             ("Patrocinan", CP.PATROCINIO_TXT[nivel]))
    for k, (rotulo, valor) in enumerate(filas):
        fila = pygame.Rect(r.x + 3, r.y + 62 + k * 41, r.width - 6, 41)
        if k % 2:
            pygame.draw.rect(screen, (240, 231, 208), fila)
        _t(screen, rotulo, (fila.x + 16, fila.centery), 18, 'negrita', D.legible(D.oscuro(tono, .2)))
        _t(screen, valor, (fila.x + 140, fila.centery), 21, 'negrita', ancho=fila.width - (250 if k < 2 else 156))
    sello = (r.right - 62, r.y + 62)                         # el sello de oro, con sus cintas
    for dx in (-24, 6):
        pygame.draw.polygon(screen, M.ROJO, [(sello[0] + dx, sello[1] + 30), (sello[0] + dx + 20, sello[1] + 30), (sello[0] + dx + 24, sello[1] + 84),
                                             (sello[0] + dx + 9, sello[1] + 72), (sello[0] + dx - 4, sello[1] + 84)])
    puntas = [(sello[0] + math.cos(i * math.pi / 16) * (52 if i % 2 else 46), sello[1] + math.sin(i * math.pi / 16) * (52 if i % 2 else 46)) for i in range(32)]
    pygame.draw.polygon(screen, D.METAL['oro'], puntas)
    pygame.draw.polygon(screen, M.TINTA, puntas, 3)
    pygame.draw.circle(screen, CREMA, sello, 38)
    pygame.draw.circle(screen, M.TINTA, sello, 38, 2)
    _escudo(screen, b, sello, 58)
    aviso = CP.validar(b) or CP.aviso_objetivo(b, liga)
    _t(screen, aviso or "Todo listo. Falta el técnico: ese eres tú.", (r.x + 18, r.bottom - 24), 18, 'negrita',
       M.ROJO if aviso else M.TINTA, ancho=r.width - 36)


_PINTORES = {'club_historia': _pintar_historia, 'club_nombre': _pintar_nombre, 'club_escudo': _pintar_escudo,
             'club_plaza': _pintar_plaza, 'club_rivales': _pintar_rivales, 'club_numeros': _pintar_numeros,
             'club_resumen': _pintar_resumen}
