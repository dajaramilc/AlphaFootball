"""
ALPHA FOOTBALL — Ver el estadio: el dibujo 3D girando, el letrero con su nombre y los cinco niveles.

Se abre con `abrir(estado, equipo, vuelve)`; sin eso muestra el de tu club y vuelve al hub.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import ciudad as C
from alpha_football import estadios
from alpha_football.ui import estadio_vivo as V
from alpha_football.ui import manga as M
from alpha_football.ui import navegacion, teclado_virtual

logger = logging.getLogger(__name__)

R_ESTADIO = pygame.Rect(16, 60, 1248, 374)
R_PANEL = pygame.Rect(16, 442, 1248, 254)            # termina en y=696 (barra de atajos)
R_LETRERO = pygame.Rect(32, 474, 736, 52)
R_ORIGINAL = pygame.Rect(786, 474, 218, 52)
R_CONSTRUIR = pygame.Rect(1020, 474, 228, 52)
NIVELES = 5
GIRO_SOLO = .1                                        # radianes por segundo
PASO_TECLA = .2
AMARILLO = (255, 201, 60)


def rect_nivel(n: int) -> pygame.Rect:
    return pygame.Rect(32 + (n - 1) * 244, 552, 236, 136)


def abrir(estado: dict, equipo=None, vuelve: str = 'league_screen') -> str:
    """Deja listo lo que se va a mirar y devuelve el nombre de la pantalla."""
    estado['estadio_ver'] = {'equipo': equipo if equipo is not None else estado.get('mi_equipo'), 'vuelve': vuelve,
                             'nivel': None, 'giro': 0.0, 'auto': 0.0, 'antes': None, 'arrastre': None,
                             'foco': None, 'texto': None, 'msg': None}
    return 'estadio_screen'


def _carrera(estado: dict, equipo) -> bool:
    mi = estado.get('mi_equipo')
    return bool(mi is not None and equipo is not None and mi.nombre == equipo.nombre and estado.get('liga') is not None
                and not estado.get('torneo_libre') and not estado.get('reto_partido'))


def _quieto(estado: dict) -> bool:
    return not estado.get('animaciones', True) or bool(M.LECTURA.get('quieto'))


def _puede_original(estado: dict, equipo) -> bool:
    return (estadios.puede_renombrar(estado, equipo)
            and estadios.partes(estado, equipo)[1] != estadios.original(estado, equipo))


def _controles(estado: dict, v: dict) -> list:
    """Lo que se recorre con ↑ ↓, de arriba abajo."""
    eq = v['equipo']
    lista = ['nombre'] if estadios.puede_renombrar(estado, eq) else []
    if _puede_original(estado, eq):
        lista.append('original')
    if _hay_construir(estado, v):
        lista.append('construir')
    return lista + [f"n{n}" for n in range(1, NIVELES + 1)] + ['volver']


def _hay_construir(estado: dict, v: dict) -> bool:
    # desde el prepartido no: la ciudad saca del día de partido
    return v['vuelve'] != 'prepartido_screen' and _carrera(estado, v['equipo'])


def _editar(estado: dict, v: dict, pad: bool = False) -> None:
    if not estadios.puede_renombrar(estado, v['equipo']):
        return
    v['texto'], v['msg'] = estadios.partes(estado, v['equipo'])[1], None
    v['giro'] = v['auto'] = 0.0                  # de frente, para ver el letrero de la fachada
    if pad:
        teclado_virtual.abrir(estado, 'texto', ok_enter=True)


def _renombrar(estado: dict, v: dict, texto: str) -> bool:
    ok, msg = estadios.renombrar(estado, texto)
    v['msg'] = (msg, not ok)
    return ok


def _hacer(estado: dict, v: dict, que: str, pad: bool = False) -> Optional[str]:
    if que == 'volver':
        return v['vuelve']
    if que == 'nombre':
        _editar(estado, v, pad)
    elif que == 'original' and _puede_original(estado, v['equipo']):
        v['texto'] = None
        _renombrar(estado, v, '')
    elif que == 'construir' and _hay_construir(estado, v):
        estado['ciudad_sel'], estado['ciudad_foco'], estado['ciudad_zona'] = 'estadio', None, None
        return 'ciudad_screen'
    elif que[0] == 'n' and que[1:].isdigit():
        v['nivel'] = int(que[1:])
    return None


def _blancos(estado: dict, v: dict) -> dict:
    r = {'nombre': R_LETRERO, 'original': R_ORIGINAL, 'construir': R_CONSTRUIR, 'volver': pygame.Rect(M.R_VOLVER)}
    r.update({f"n{n}": rect_nivel(n) for n in range(1, NIVELES + 1)})
    hay = _controles(estado, v)
    return {k: r[k] for k in hay}


def _tecla_texto(estado: dict, v: dict, ev) -> None:
    if ev.key == pygame.K_ESCAPE:
        v['texto'], v['msg'] = None, None
    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        if _renombrar(estado, v, v['texto']):
            v['texto'] = None
    elif ev.key == pygame.K_BACKSPACE:
        v['texto'], v['msg'] = v['texto'][:-1], None
    else:
        letra = getattr(ev, 'unicode', '')
        if letra and letra.isprintable() and len(v['texto']) < estadios.MAX:
            v['texto'], v['msg'] = v['texto'] + letra, None


def _eventos(estado: dict, v: dict) -> Optional[str]:
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            return 'menu'
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            v['arrastre'] = None
        elif ev.type == pygame.MOUSEMOTION and v['arrastre'] is not None:
            if not ev.buttons[0]:
                v['arrastre'] = None
            else:
                v['giro'] += (ev.pos[0] - v['arrastre']) * .01
                v['arrastre'] = ev.pos[0]
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if R_ESTADIO.collidepoint(ev.pos):
                v['arrastre'] = ev.pos[0]
                continue
            que = next((k for k, r in _blancos(estado, v).items() if r.collidepoint(ev.pos)), None)
            if v['texto'] is not None:
                if que == 'nombre':
                    continue
                v['texto'] = None
            v['foco'] = None
            if que:
                destino = _hacer(estado, v, que)
                if destino:
                    return destino
        elif ev.type == pygame.KEYDOWN:
            if v['texto'] is not None:
                _tecla_texto(estado, v, ev)
                continue
            pad = bool(getattr(ev, 'mando', None))
            if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                return v['vuelve']
            if ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                v['giro'] += PASO_TECLA if ev.key == pygame.K_RIGHT else -PASO_TECLA
            elif ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                lista = _controles(estado, v)
                paso = -1 if ev.key == pygame.K_UP or (ev.key == pygame.K_TAB and ev.mod & pygame.KMOD_SHIFT) else 1
                i = lista.index(v['foco']) if v['foco'] in lista else (-1 if paso > 0 else 0)
                v['foco'] = lista[(i + paso) % len(lista)]
            elif ev.key in navegacion.ACEPTAR:
                destino = _hacer(estado, v, v['foco'] or 'nombre', pad)
                if destino:
                    return destino
            elif ev.key == pygame.K_r:
                _editar(estado, v)
            elif pygame.K_1 <= ev.key <= pygame.K_5:
                v['nivel'] = ev.key - pygame.K_0
    return None


# ════════════════════════════════════════════════════════════ dibujo

def _candado(screen, x: int, cy: int) -> None:
    pygame.draw.arc(screen, M.TINTA, (x + 3, cy - 13, 12, 18), 0, 3.15, 3)
    pygame.draw.rect(screen, M.TINTA, (x, cy - 4, 18, 14))


def _letrero(screen, estado: dict, v: dict, marca: str, propio: str, puede: bool) -> None:
    r = R_LETRERO
    pygame.draw.rect(screen, M.PAPEL, r)
    x = r.x
    if marca:
        nombre, px = M.caber(marca, 300, 28, 'titulo', 18)
        caja = pygame.Rect(r.x, r.y, M.fuente(px, 'titulo').size(nombre)[0] + 50, r.h)
        pygame.draw.rect(screen, AMARILLO, caja)
        pygame.draw.line(screen, M.TINTA, caja.topright, caja.bottomright, 3)
        _candado(screen, caja.x + 12, caja.centery)
        M.texto(screen, nombre, (caja.x + 38, caja.centery), px, 'titulo', M.TINTA, 'midleft')
        x = caja.right
    editando = v['texto'] is not None
    cuenta = 150 if editando else 140 if puede else 20
    d = M.texto(screen, propio, (x + 14, r.centery), 30, 'titulo', M.TINTA, 'midleft', r.right - x - cuenta, 18)
    if editando:
        if _quieto(estado) or (pygame.time.get_ticks() // 500) % 2 == 0:
            pygame.draw.rect(screen, M.TINTA, ((d.right if propio else x + 14) + 3, r.centery - 15, 3, 30))
        M.texto(screen, f"{len(v['texto'])} de {estadios.MAX}", (r.right - 14, r.centery), 17, 'negrita', M.GRIS,
                'midright')
        pygame.draw.rect(screen, M.ROJO, r, 4)
    elif puede:
        M.texto(screen, "Editar (R)", (r.right - 14, r.centery), 17, 'negrita', M.ROJO, 'midright')


def _explica(estado: dict, v: dict, marca: str, puede: bool) -> tuple:
    if v['msg']:
        return v['msg'][0], (255, 150, 150) if v['msg'][1] else (150, 232, 170)
    if v['texto'] is not None:
        return "Enter guarda · ESC cancela · vacío vuelve al original", M.PAPEL
    if marca and _carrera(estado, v['equipo']):
        from alpha_football import patrocinios as P
        contrato = P.datos(estado)['contratos'].get('estadio') or {}
        hasta = int(estado.get('temporada', 1) or 1) + max(1, int(contrato.get('anios', 1) or 1)) - 1
        return f"{marca} va por contrato con el patrocinador hasta la temporada {hasta}.", AMARILLO
    if marca:
        return f"{marca} va por contrato con el patrocinador.", AMARILLO
    if puede:
        return "Nadie compró el nombre, así que es todo tuyo.", M.PAPEL
    return f"Es la casa de {v['equipo'].nombre}: aquí solo se mira.", M.PAPEL


def _tarjeta_club(screen, equipo, nivel: int, hoy: int, obra: Optional[dict]) -> None:
    aforo = f"{C.AFORO[nivel - 1]:,}".replace(',', '.')
    if nivel != hoy and not (obra and nivel == obra['a']):
        linea = f"Así quedaría: nivel {nivel} de {NIVELES} · {aforo} personas"
    elif obra and nivel == obra['a']:
        linea = f"En obra hacia el nivel {nivel}: {obra['hechos']} de {obra['total']} días · {aforo}"
    else:
        linea = f"Ciudad deportiva: nivel {nivel} de {NIVELES} · {aforo} personas"
    nombre, px = M.caber(equipo.nombre, 440, 28, 'titulo', 18)
    ancho = max(M.fuente(px, 'titulo').size(nombre)[0], M.fuente(16, 'negrita').size(linea)[0]) + 92
    r = pygame.Rect(R_ESTADIO.x + 12, R_ESTADIO.y + 12, ancho, 68)
    pygame.draw.rect(screen, M.TINTA, r)
    M.insignia(screen, equipo, (r.x + 36, r.centery), 50)
    M.texto(screen, nombre, (r.x + 72, r.y + 22), px, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, linea, (r.x + 72, r.y + 50), 16, 'negrita', AMARILLO, 'midleft')


_GUARDADA: dict = {}
MS_REDIBUJO = 50                                       # la escena entera cuesta ~15 ms: a 20 por segundo sobra


def _escena(screen, estado: dict, v: dict, nivel: int, partes: tuple, sube: float) -> None:
    eq, ahora = v['equipo'], pygame.time.get_ticks()
    antes, v['antes'] = v['antes'], ahora
    quieto = _quieto(estado)
    if not quieto and antes is not None and v['texto'] is None and v['arrastre'] is None:
        v['auto'] += min(100, ahora - antes) / 1000 * GIRO_SOLO
    yaw = V.yaw_de(eq) + v['giro'] + v['auto']
    clave = (eq.nombre, tuple(V.colores(eq)['c']), nivel, partes, round(v['giro'], 3), round(sube, 3), quieto)
    if _GUARDADA.get('clave') != clave or (not quieto and ahora - _GUARDADA['ms'] >= MS_REDIBUJO):
        s = _GUARDADA.get('img') or pygame.Surface(R_ESTADIO.size)
        V.dibujar(s, s.get_rect(), eq, nivel, partes, yaw, 2.0 if quieto else ahora / 1000, sube)
        _GUARDADA.update(clave=clave, img=s, ms=ahora)
    screen.blit(_GUARDADA['img'], R_ESTADIO)


def _niveles(screen, v: dict, partes: tuple, visto: int, hoy: int, mouse) -> None:
    eq = v['equipo']
    nombres = V.niveles(eq)
    for n in range(1, NIVELES + 1):
        r = rect_nivel(n)
        elegido = n == visto
        M.boton(screen, r, '', r.collidepoint(mouse), registrar=False)
        pygame.draw.rect(screen, M.ROJO if elegido else M.PAPEL, r)
        screen.blit(V.lamina(eq, n, partes, (230, 92)), (r.x + 3, r.y + 3))
        color = M.PAPEL if elegido else M.TINTA
        lineas, px = M.lineas_que_caben(f"{n}. {nombres[n - 1]}", r.w - 12, 15, 'negrita', 2, 14)
        for i, ln in enumerate(lineas):
            M.texto(screen, ln, (r.x + 6, r.y + 105 + i * 17 + (8 if len(lineas) == 1 else 0)), px, 'negrita', color,
                    'midleft', r.w - 12, 14)
        if n == hoy:
            M.etiqueta(screen, "HOY", (r.x + 6, r.y + 6), 14, M.TINTA)
        if r.collidepoint(mouse) and not elegido:
            pygame.draw.rect(screen, AMARILLO, r, 3)


def _pintar(screen, estado: dict, v: dict, mouse) -> None:
    eq = v['equipo']
    carrera = _carrera(estado, eq)
    if carrera and C.asegurar(estado) is not None:
        C.revisar_jornada(estado)
    hoy = C.nivel_estadio(estado, eq)
    obra = C.obra_de(estado, 'estadio') if carrera else None
    nivel = v['nivel'] or (obra['a'] if obra else hoy)
    sube = 1.0
    if obra and nivel == obra['a']:
        sube = .35 + .65 * min(1.0, obra['hechos'] / max(1, obra['total']))
    marca, propio = estadios.partes(estado, eq)
    puede = estadios.puede_renombrar(estado, eq)
    escrito = v['texto'] if v['texto'] is not None else propio

    M.papel(screen)
    M.cabecera(screen, "El estadio", mouse, ' '.join(p for p in (marca, escrito) if p))
    _escena(screen, estado, v, nivel, (marca, escrito), sube)
    pygame.draw.rect(screen, M.TINTA, R_ESTADIO, 3)
    _tarjeta_club(screen, eq, nivel, hoy, obra)
    M.etiqueta(screen, "Arrastra o usa ← → para girar", (R_ESTADIO.x + 12, R_ESTADIO.bottom - 36), 15, M.TINTA)

    pygame.draw.rect(screen, M.TINTA, R_PANEL)
    M.texto(screen, "Nombre del estadio", (R_LETRERO.x, 460), 16, 'negrita', M.PAPEL, 'midleft')
    _letrero(screen, estado, v, marca, escrito, puede)
    frase, color = _explica(estado, v, marca, puede)
    M.texto(screen, frase, (R_LETRERO.x, 539), 16, 'negrita', color, 'midleft', R_PANEL.w - 40, 14)
    if _puede_original(estado, eq):
        M.boton(screen, R_ORIGINAL, "Volver al original", R_ORIGINAL.collidepoint(mouse), px=18, registrar=False)
    if _hay_construir(estado, v):
        M.boton(screen, R_CONSTRUIR, "Construir en la ciudad", R_CONSTRUIR.collidepoint(mouse), px=18,
                principal=True, registrar=False)
    _niveles(screen, v, (marca, propio), nivel, hoy, mouse)
    foco = _blancos(estado, v).get(v['foco'])
    if foco:
        pygame.draw.rect(screen, AMARILLO, foco.inflate(8, 8), 4)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Devuelve la pantalla a la que se va, o None para seguir aquí."""
    try:
        v = estado.get('estadio_ver')
        if not v:
            abrir(estado)
            v = estado['estadio_ver']
        if v['equipo'] is None:
            return v['vuelve']
        navegacion.propio()
        destino = _eventos(estado, v)
        estado['texto_activo'] = v['texto'] is not None and not destino
        if destino:
            v['texto'] = v['arrastre'] = None
            return destino
        _pintar(screen, estado, v, pygame.mouse.get_pos())
        return None
    except Exception as e:
        logger.error(f"Error en estadio_screen: {e}", exc_info=True)
        estado['texto_activo'] = False
        return (estado.get('estadio_ver') or {}).get('vuelve', 'league_screen')
