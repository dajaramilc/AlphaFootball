# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — RUEDA DE PRENSA. Pantalla completa sobre el prepartido (previa) y el postpartido.
No es una pantalla de main: quien la usa le entrega las teclas y el clic de su cuadro (`manejar`, que los consume) y
la dibuja al final (`dibujar`). Tres fases: la pregunta con sus cuatro respuestas, lo que movió cada respuesta y, al
final, la portada del periódico (conf['cierre']).
Teclado: 1-4 responden · flechas y Enter eligen · S o Esc salta · tras responder, Enter / Espacio sigue.
La lógica (efectos, noticias, promesas) vive en `prensa.py`; la sala, en `prensa_sala.py`; la portada y el balance, en
`prensa_portada.py`.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import prensa, sonidos
from alpha_football.ui import botones_mando as PAD
from alpha_football.ui import manga as M
from alpha_football.ui import navegacion
from alpha_football.ui import prensa_gente as PG
from alpha_football.ui import prensa_portada as PP
from alpha_football.ui import prensa_sala as PS

logger = logging.getLogger(__name__)

R_PANEL = pygame.Rect(0, 0, 1280, 720)
R_SALTAR = pygame.Rect(M.R_VOLVER.right - 208, M.R_VOLVER.y, 208, M.R_VOLVER.height)
R_SEGUIR = pygame.Rect(976, 634, 284, 62)
R_CLAVE = pygame.Rect(976, 480, 284, 144)          # la consecuencia que más pesa, en grande
_Y_RESPUESTAS = 480
_TECLAS_RESPUESTA = {pygame.K_1: 0, pygame.K_KP1: 0, pygame.K_2: 1, pygame.K_KP2: 1,
                     pygame.K_3: 2, pygame.K_KP3: 2, pygame.K_4: 3, pygame.K_KP4: 3}
_TECLAS_CERRAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_BACKSPACE)
_ETIQUETA_TONO = {'motivador': "Motivador", 'provocador': "Provocador", 'humilde': "Humilde", 'agresivo': "Agresivo",
                  'ironico': "Irónico", 'diplomatico': "Diplomático", 'elogioso': "Elogioso", 'evasivo': "Evasivo"}
# lo de esta pantalla que no va en la partida guardada: qué paso se ve, desde cuándo y qué respuesta está marcada
_vista: dict = {'paso': None, 'rueda': None, 'desde': None, 'cursor': None, 'raton': None, 'pistas': {}}


def tonos_de(ov: dict) -> list:
    """Los tonos que ofrece esta pregunta (cuatro, en el orden del banco): los que encajan con el momento."""
    return [t for t in (ov.get('pregunta') or {}).get('respuestas', {}) if t in prensa.TONOS][:4]


def rect_respuesta(i: int) -> pygame.Rect:
    return pygame.Rect(20 + i * 313, _Y_RESPUESTAS, 301, 216)


def rect_letrero(i: int) -> pygame.Rect:
    """Rectángulo del letrero delantero del asiento `i` (0, 1 o 2)."""
    r = pygame.Rect(0, 0, 204, 40)
    r.midbottom = (PS.R_DENTRO.x + PS.ASIENTOS[i], PS.R_DENTRO.bottom - 4)
    return r


def activo(estado: dict, fase: Optional[str] = None) -> bool:
    """¿Hay una conferencia abierta (de esa fase, si se indica)?"""
    ov = estado.get('prensa_overlay')
    return bool(ov) and (fase is None or ov.get('fase') == fase)


def quienes(estado: dict, ov: dict) -> list:
    """[(Persona, boca)] de la mesa: tu técnico, uno de tus jugadores o los dos. Contesta siempre el primero."""
    from alpha_football.ui import figuras_tinta as F, laminas as L
    from alpha_football.aspecto import salto_guardado
    boca = 1 if ov.get('respuesta') is not None else 0
    j = prensa.orador(estado, ov)
    jugador = F.persona(j, estado.get('mi_equipo'), salto_guardado(estado, j)) if j is not None else None
    if jugador is not None and ov.get('habla') == 'jugador':
        return [(jugador, boca)]
    dt = L.dt_de(estado)
    return [(dt, boca), (jugador, 0)] if jugador is not None and ov.get('habla') == 'dos' else [(dt, boca)]


def _pregunta(ov: dict) -> dict:
    """La entrada de la pregunta actual (vacía en una conferencia vieja, sin lista)."""
    lista, i = ov.get('preguntas') or [], int(ov.get('i') or 0)
    return lista[i] if i < len(lista) and isinstance(lista[i], dict) else {}


def _medio(ov: dict) -> str:
    medio = _pregunta(ov).get('medio')
    return medio if medio in prensa.MEDIOS else 'serio'


def _al_dia(ov: dict) -> dict:
    """Los datos de la vista; empiezan de cero con cada pregunta, respuesta o cierre."""
    paso = (ov.get('clave'), ov.get('fase'), ov.get('i') or 0, ov.get('respuesta') is not None, bool(ov.get('cierre')))
    if _vista['rueda'] is not ov or _vista['paso'] != paso:
        _vista.update(rueda=ov, paso=paso, desde=None, cursor=None, raton=None, pistas={},
                      inicio=None, fondo=None, aclara=None, adelantado=False, fallo=False,
                      raton_letrero='nuevo', rect_globo=None, rect_ficha=None)
    return _vista


# ════════════════════════════════════════════════════════════ teclas y clics
def manejar(estado: dict, teclas: list, click_pos) -> None:
    """Modal: quien llama descarta sus propias teclas y su clic cuando el overlay está activo."""
    ov = estado.get('prensa_overlay')
    if not ov:
        return
    try:
        v = _al_dia(ov)
        if v['desde'] is None:                         # ni una tecla pasa mientras se prepara la escena
            return
        teclas = teclas or []
        if pygame.K_ESCAPE in teclas:
            prensa.saltar(estado)
            return
        if ov.get('cierre'):
            if any(k in _TECLAS_CERRAR for k in teclas) or (click_pos and PP.R_CERRAR.collidepoint(click_pos)):
                prensa.saltar(estado)                     # con la portada ya hecha, solo cierra
            return
        if ov.get('respuesta') is not None:               # ya respondió: ver las consecuencias y seguir
            if any(k in _TECLAS_CERRAR for k in teclas) or (click_pos and R_SEGUIR.collidepoint(click_pos)):
                if not prensa.siguiente(estado):
                    if ov.get('cierre'):
                        sonidos.tocar('papel')
                    else:
                        prensa.saltar(estado)
            return
        tonos = tonos_de(ov)
        for k in teclas:
            i = None
            if k in _TECLAS_RESPUESTA:
                i = _TECLAS_RESPUESTA[k]
            elif k == pygame.K_s:
                prensa.saltar(estado)
                return
            elif k in (pygame.K_LEFT, pygame.K_RIGHT) and tonos:
                paso = 1 if k == pygame.K_RIGHT else -1
                v['cursor'] = (0 if paso > 0 else len(tonos) - 1) if v['cursor'] is None else (v['cursor'] + paso) % len(tonos)
            elif k in navegacion.ACEPTAR:                 # sin nada marcado, Enter no contesta por ti
                i = v['cursor']
            if i is not None and i < len(tonos):
                _responder(estado, ov, tonos[i])
                return
        if click_pos:
            if R_SALTAR.collidepoint(click_pos):
                prensa.saltar(estado)
                return
            for i, tono in enumerate(tonos):
                if rect_respuesta(i).collidepoint(click_pos):
                    _responder(estado, ov, tono)
                    return
    except Exception as e:
        logger.error(f"Error al manejar la conferencia de prensa: {e}", exc_info=True)
        estado.pop('prensa_overlay', None)                # un overlay roto no debe dejar al usuario atrapado


def _responder(estado: dict, ov: dict, tono: str) -> None:
    prensa.responder(estado, ov, tono)
    if ov.get('respuesta') is not None:
        sonidos.tocar('flash')


# ════════════════════════════════════════════════════════════ piezas sobre la escena
def _globo(screen, r: pygame.Rect, punta: tuple, base: int, borde=M.TINTA) -> None:
    """Un globo de diálogo cuya cola sale de `base` (una x del borde de abajo) y termina en `punta`."""
    cola = [(base - 20, r.bottom - 8), (base + 20, r.bottom - 8), punta]
    pygame.draw.rect(screen, borde, r.inflate(8, 8), border_radius=26)
    M.poligono(screen, [(cola[0][0] - 7, cola[0][1]), (cola[1][0] + 7, cola[1][1]), (punta[0], punta[1] + 9)], borde)
    pygame.draw.rect(screen, M.PAPEL, r, border_radius=22)
    M.poligono(screen, cola, M.PAPEL)


def _lineas(screen, t: str, rect: pygame.Rect, px: int, estilo: str, maximo: int, color=M.TINTA, ancla: str = 'midleft', minimo: int = 15) -> None:
    """`t` centrado de alto en `rect`, con la letra más grande que quepa en `maximo` líneas y en su alto."""
    ls, px = M.lineas_que_caben(t, rect.width, px, estilo, maximo, minimo)
    while px > minimo and len(ls) * px * 1.16 > rect.height:
        px -= 1
        ls = M.lineas(t, rect.width, px, estilo, maximo)
    x = rect.x if ancla == 'midleft' else rect.centerx
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, rect.centery + round((i - (len(ls) - 1) / 2) * px * 1.16)), px, estilo, color, ancla)


def _pregunta_en_globo(screen, ov: dict, medio: str) -> pygame.Rect:
    e = PS.R_DENTRO
    d = PG.DIARIOS.get(medio, PG.DIARIOS['serio'])
    t = str((ov.get('pregunta') or {}).get('texto', ''))
    ls, px = M.lineas_que_caben(t, 594, 27, 'negrita', 3, 16)
    paso = round(px * 1.16)
    r = pygame.Rect(e.x + 14, e.y + 12, 634, 58 + paso * len(ls))
    x = e.x + PS.x_de(ov, medio)
    _globo(screen, r, (x - 30, max(r.bottom + 22, e.y + 162)), max(r.x + 50, x - 60))
    m = prensa.MEDIOS.get(medio, prensa.MEDIOS['serio'])
    tira = pygame.Rect(r.x + 18, r.y + 10, 0, 30)
    tira.width = M.fuente(22, 'negrita').size(m['nombre'])[0] + 28
    pygame.draw.rect(screen, d['color'], tira)
    M.texto(screen, m['nombre'], tira.center, 22, 'negrita', d['tinta'], 'center')
    M.texto(screen, PS.periodista_nombre(ov, medio), (tira.right + 14, tira.centery), 17, 'texto', M.GRIS, 'midleft', r.right - tira.right - 30)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.x + 20, r.y + 48 + paso // 2 + i * paso), px, 'negrita', ancla='midleft')
    return r


def _respuesta_en_globo(screen, estado: dict, ov: dict) -> None:
    e, resp = PS.R_DENTRO, ov['respuesta']
    cara = e.x + PS.asientos_de(len(PS.nombres(estado, ov)))[0]
    r = pygame.Rect(cara - 640, e.y + 12, 540, 122)
    _globo(screen, r, (cara - 54, e.y + 168), r.right - 50)
    M.texto(screen, f"En tono {_ETIQUETA_TONO.get(resp.get('tono'), '').lower()}", (r.x + 22, r.y + 20), 17, 'texto', M.GRIS, 'midleft')
    _lineas(screen, f"«{resp.get('texto', '')}»", pygame.Rect(r.x + 22, r.y + 34, r.width - 44, 86), 27, 'negrita', 3)


def _cara_rival(estado: dict, ov: dict, w: int, h: int) -> pygame.Surface:
    """El técnico rival que declaró, por su nombre."""
    from alpha_football import entrenadores
    from alpha_football.ui import laminas as L
    nombre = str(ov.get('dt_rival') or '')
    dt = next((d for d in entrenadores.dts(estado)['por_club'].values() if isinstance(d, dict) and d.get('nombre') == nombre), {'nombre': nombre})
    return L.retrato(L.tecnico_rival(dt, str(ov.get('rival') or '')), w, h)


R_RINCON = pygame.Rect(PS.R_DENTRO.right - 420, PS.R_DENTRO.y + 10, 408, 96)     # el televisor o el recorte


def _tele(screen, estado: dict, ov: dict) -> None:
    """Lo que declaró el técnico rival, en el televisor de la sala."""
    r = R_RINCON
    pygame.draw.rect(screen, M.TINTA, r.inflate(10, 10), border_radius=8)
    pygame.draw.rect(screen, (28, 34, 44), r, border_radius=4)
    cara = pygame.Rect(r.x, r.y, 88, r.height)
    screen.blit(_cara_rival(estado, ov, *cara.size), cara)
    rival = PP.club_rival(estado, ov)
    M.insignia(screen, rival, (r.right - 26, r.y + 24), 36)
    M.texto(screen, str(ov.get('dt_rival') or ''), (cara.right + 12, r.y + 16), 17, 'negrita', M.PAPEL, 'midleft', r.right - cara.right - 64, 14)
    _lineas(screen, f"«{ov['declaracion']}»", pygame.Rect(cara.right + 12, r.y + 28, r.right - cara.right - 62, 66), 17, 'texto', 4, M.PAPEL, minimo=14)


def _recorte(screen, frase: str) -> None:
    """La promesa que te recuerdan, recortada del periódico."""
    def crear():
        w, h = R_RINCON.width, R_RINCON.height + 6
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        borde = [(4, 6), (70, 2), (150, 7), (240, 3), (330, 6), (w - 4, 2), (w - 8, 46), (w - 3, h - 6), (300, h - 2), (210, h - 7), (110, h - 3), (6, h - 6), (9, 52)]
        M.poligono(s, borde, (240, 233, 214))
        pygame.draw.polygon(s, M.TINTA, borde, 3)
        M.texto(s, "Lo dijo antes del partido", (22, 20), 17, 'negrita', M.ROJO, 'midleft')
        _lineas(s, f"«{frase}»", pygame.Rect(22, 32, w - 44, h - 42), 22, 'negrita', 3)
        pygame.draw.rect(s, (214, 196, 140), (w - 96, 0, 70, 16))
        return pygame.transform.rotozoom(s, 1.6, 1)
    img = M.capa(('prensa recorte', frase), crear)
    screen.blit(img, img.get_rect(center=R_RINCON.center))


def _letreros(screen, estado: dict, ov: dict, medio: str) -> None:
    """Delante de cada periodista presente, su diario y cómo se lleva contigo. No toma foco de teclado ni control."""
    tratos = prensa.trato(estado)
    for i, (k, _idx) in enumerate(PS.presentes(ov)):
        d, m = PG.DIARIOS[k], prensa.MEDIOS[k]
        trato_k = int(tratos.get(k, 50))
        r = rect_letrero(i)
        pygame.draw.rect(screen, M.TINTA, r.inflate(4, 4))
        pygame.draw.rect(screen, d['color'] if k == medio else (52, 52, 52), r)
        letra = d['tinta'] if k == medio else M.PAPEL
        PP.carita(screen, (r.x + 18, r.centery), 12, 1 if trato_k >= 70 else -1 if trato_k <= 30 else 0)
        M.texto(screen, m['nombre'], (r.x + 38, r.y + 14), 17, 'negrita', letra, 'midleft', r.width - 46, 14)
        b = pygame.Rect(r.x + 38, r.bottom - 13, r.width - 50, 8)
        pygame.draw.rect(screen, M.TINTA, b.inflate(4, 4))
        pygame.draw.rect(screen, (150, 150, 150), b)
        pygame.draw.rect(screen, M.PAPEL, (b.x, b.y, round(b.width * trato_k / 100), b.height))


def _ficha_letrero(screen, ov: dict, mouse_pos, v: dict, globo: Optional[pygame.Rect]) -> Optional[pygame.Rect]:
    """Recuadro chico al pasar el ratón por un letrero; no sale nada al entrar ni tapa pregunta ni respuestas."""
    v['rect_ficha'] = None
    if v.get('raton_letrero') == 'nuevo':
        v['raton_letrero'] = mouse_pos
        return None
    if v.get('raton_letrero') is not None:
        if mouse_pos == v['raton_letrero']:
            return None
        v['raton_letrero'] = None
    elegido = None
    for i, (k, _idx) in enumerate(PS.presentes(ov)):
        r_let = rect_letrero(i)
        if r_let.collidepoint(mouse_pos):
            elegido = (k, r_let)
            break
    if elegido is None:
        return None
    k, r_let = elegido
    d, m = PG.DIARIOS[k], prensa.MEDIOS[k]
    nombre_p = PS.periodista_nombre(ov, k)
    gustan = ", ".join(_ETIQUETA_TONO.get(t, t) for t in m.get('gustan') or ())
    molestan = ", ".join(_ETIQUETA_TONO.get(t, t) for t in m.get('molestan') or ())
    ancho, pad = 396, 12
    interno = ancho - pad * 2
    ls_car = M.lineas(m.get('caracter', ''), interno, 15, 'texto', 2)
    alto = 28 + 24 + 19 * len(ls_car) + 6 + 19 + 19 + 10
    r = pygame.Rect(0, 0, ancho, alto)
    r.midbottom = (r_let.centerx, r_let.y - 6)
    r.clamp_ip(PS.R_DENTRO.inflate(-16, -8))
    # Garantiza que nunca tape el globo de pregunta ni las respuestas de abajo
    if globo is not None and r.colliderect(globo):
        r.x = min(PS.R_DENTRO.right - r.width - 10, max(globo.right + 10, r.x))
    if r.bottom >= _Y_RESPUESTAS - 4:
        r.bottom = _Y_RESPUESTAS - 4
    pygame.draw.rect(screen, M.PAPEL, r.inflate(6, 6))
    pygame.draw.rect(screen, M.TINTA, r)
    tira = pygame.Rect(r.x, r.y, r.width, 28)
    pygame.draw.rect(screen, d['color'], tira)
    M.texto(screen, m['nombre'], (tira.x + pad, tira.centery), 18, 'negrita', d['tinta'], 'midleft', interno, 14)
    y = tira.bottom + 14
    M.texto(screen, f"{nombre_p} · pregunta por {m.get('tema', '')}", (r.x + pad, y), 16, 'negrita', M.PAPEL, 'midleft', interno, 13)
    y += 12
    for ln in ls_car:
        M.texto(screen, ln, (r.x + pad, y + 9), 15, 'texto', M.GRIS_CLARO, 'midleft', interno, 13)
        y += 19
    y += 6
    M.texto(screen, f"Le gusta: {gustan}", (r.x + pad, y + 8), 15, 'negrita', M.PAPEL, 'midleft', interno, 13)
    y += 19
    M.texto(screen, f"Le molesta: {molestan}", (r.x + pad, y + 8), 15, 'negrita', M.ROJO_CLARO, 'midleft', interno, 13)
    v['rect_ficha'] = r
    return r


def _progreso(screen, ov: dict, derecha: int) -> None:
    """Las preguntas de la rueda, una casilla por cada una."""
    n, i = max(1, len(ov.get('preguntas') or [])), int(ov.get('i') or 0)
    y, x = M.R_CABECERA.centery, derecha - n * 26
    for k in range(n):
        q = pygame.Rect(x + k * 26, y - 9, 18, 18)
        hecha = k < i or (k == i and ov.get('respuesta') is not None)
        pygame.draw.rect(screen, M.PAPEL, q, 0 if hecha else 2)
        if hecha:
            M.signo(screen, '✓', q.inflate(-6, -7), M.TINTA)
        elif k == i:
            pygame.draw.rect(screen, M.PAPEL, q.inflate(-8, -8))
    M.texto(screen, f"Pregunta {i + 1} de {n}", (x - 10, y), 18, 'negrita', M.PAPEL, 'midright')


# ════════════════════════════════════════════════════════════ las respuestas
def _marcada(estado: dict, tonos: list, mouse_pos, v: dict):
    """La respuesta señalada: donde esté el foco de las flechas o del control, o donde se mueva el ratón."""
    foco = navegacion.enfocado() if navegacion.activa(estado) and navegacion.hay_ventana() else None
    for i in range(len(tonos)):
        r = rect_respuesta(i)
        if (foco and foco['rect'] == r) or (r.collidepoint(mouse_pos) and mouse_pos != v['raton']):
            v['cursor'] = i
    v['raton'] = mouse_pos
    return v['cursor']


def _tarjeta(screen, i: int, tono: str, frase: str, pistas: list, elegida: bool) -> None:
    r = rect_respuesta(i)
    M.vineta(screen, r, M.TINTA if elegida else M.PAPEL)
    letra, suave = (M.PAPEL, M.GRIS_CLARO) if elegida else (M.TINTA, M.GRIS)
    if elegida:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 10, r.height))
    navegacion.registrar(r, _ETIQUETA_TONO[tono], principal=i == 0)       # el foco arranca aquí, no en Saltar
    PAD.numero(screen, i + 1, (r.right - 26, r.y + 27), 40, suave, elegida)
    M.texto(screen, _ETIQUETA_TONO[tono], (r.x + 24, r.y + 27), 36, 'titulo', letra, 'midleft')
    alto = 22 * len(pistas)
    _lineas(screen, frase, pygame.Rect(r.x + 24, r.y + 48, r.width - 40, r.height - 66 - alto), 21, 'negrita', 5, letra)
    if pistas:
        pygame.draw.line(screen, suave, (r.x + 24, r.bottom - alto - 13), (r.right - 16, r.bottom - alto - 13), 1)
    for k, p in enumerate(pistas):
        y = r.bottom - alto + 22 * k + 2
        cual = PP.tipo_de_pista(p)
        malo = M.ROJO_CLARO if elegida else M.ROJO
        PP.icono_pista(screen, cual, (r.x + 32, y), malo if cual == 'riesgo' else letra)
        M.texto(screen, p, (r.x + 48, y), 16, 'texto', malo if cual == 'riesgo' else letra, 'midleft', r.width - 62, 14)


def _opciones(screen, estado: dict, ov: dict, mouse_pos, v: dict) -> None:
    tonos = tonos_de(ov)
    cursor = _marcada(estado, tonos, mouse_pos, v)
    for i, tono in enumerate(tonos):
        if tono not in v['pistas']:
            v['pistas'][tono] = prensa.pistas(estado, ov, tono)
        _tarjeta(screen, i, tono, ov['pregunta']['respuestas'][tono], v['pistas'][tono], i == cursor)


# ════════════════════════════════════════════════════════════ lo que movió
def _lo_que_pesa(resp: dict, re: dict) -> str:
    """De todos los efectos, el que más conviene recordar."""
    efectos = [str(x) for x in resp.get('efectos') or []]
    for si, palabra in ((re.get('contradice'), "contradices"), (re.get('promesa'), "promesa"), (re.get('cansado'), "siempre"), (re.get('tarjetas'), "tarjetas")):
        hallado = next((x for x in efectos if si and palabra in x), None)
        if hallado:
            return hallado
    return efectos[0] if efectos else "Nada. Los periodistas ya guardaron la grabadora."


def _consecuencias(screen, estado: dict, ov: dict, mouse_pos, t: float) -> None:
    re = ((ov.get('dadas') or [{}])[-1] or {}).get('reacciones') or {}
    PP.balance(screen, estado, ov, re, pygame.Rect(20, _Y_RESPUESTAS, 942, 216), t)
    M.vineta(screen, R_CLAVE, M.TINTA)
    _lineas(screen, _lo_que_pesa(ov['respuesta'], re), R_CLAVE.inflate(-36, -20), 25, 'negrita', 5, M.PAPEL)
    n, i = len(ov.get('preguntas') or []), int(ov.get('i') or 0)
    M.boton(screen, R_SEGUIR, "Siguiente pregunta" if i + 1 < n else "Ver la portada", R_SEGUIR.collidepoint(mouse_pos), principal=True, px=24)


def _adelantar(estado: dict, ov: dict, medio: str) -> None:
    """Lo que puede venir después se pinta mientras el usuario lee la rueda."""
    lista, i = ov.get('preguntas') or [], int(ov.get('i') or 0)
    if i + 1 < len(lista):
        proxima = dict(ov, i=i + 1, respuesta=None)
        PS.alistar(estado, proxima, _medio(proxima), turno=2)
    if ov.get('respuesta') is None:
        for tono in tonos_de(ov):
            for gusto in (0, 1, -1):
                reaccion = dict(ov, respuesta={'tono': tono}, dadas=[{'reacciones': {'medio': gusto}}])
                PS.alistar(estado, reaccion, medio, turno=2)
    gente = quienes(estado, dict(ov, respuesta={}))
    for favorable in (0, 1, -1):
        PP.alistar(estado, gente, favorable, turno=2)


def _oscurecer(screen, u: float) -> None:
    luz = round(255 * (1 - max(0, min(1, u))))
    screen.fill((luz, luz, luz), special_flags=pygame.BLEND_RGB_MULT)


def _cargando(screen, ms: int, quieto: bool) -> None:
    screen.fill(M.TINTA)
    M.texto(screen, "CARGANDO", (640, 340), 58, 'titulo', M.PAPEL, 'center')
    for i in range(3):
        color = M.PAPEL if quieto or i <= ms // 220 % 3 else (80, 80, 80)
        pygame.draw.circle(screen, color, (620 + i * 20, 390), 5)


def _entrada(screen, estado, ov, v, medio, quieto, ahora) -> bool:
    """True cuando se puede pintar la sala. Hasta entonces conserva la imagen de la que se viene."""
    if v['desde'] is not None:
        return True
    if v['aclara'] is not None:
        if quieto or ahora - v['aclara'] >= 300 or ahora - v['inicio'] >= 4000:
            v['desde'] = ahora
        return True
    if v['inicio'] is not None and ahora - v['inicio'] >= 4000:
        v.update(desde=ahora, fondo=None)
        return True
    lista = False
    if not v['fallo']:
        try:
            lista = (PP.alistar(estado, quienes(estado, ov), int(ov['cierre'].get('favorable') or 0)) if ov.get('cierre')
                     else PS.alistar(estado, ov, medio))
        except Exception as e:
            logger.warning(f"No se pudo alistar la rueda de prensa: {e}")
            v['fallo'] = True
    if v['inicio'] is None:
        if lista:
            v['desde'] = ahora
            return True
        v.update(inicio=ahora, fondo=None if quieto else screen.copy())
    ms = ahora - v['inicio']
    if not quieto and v['fondo'] is not None and ms < 250:
        screen.blit(v['fondo'], (0, 0))
        _oscurecer(screen, ms / 250)
        return False
    if not lista:
        _cargando(screen, ms, quieto)
        return False
    v['fondo'] = None
    if quieto:
        v['desde'] = ahora
    else:
        v['aclara'] = ahora
    return True


def dibujar(screen, estado: dict, mouse_pos=(0, 0)) -> None:
    """Un cuadro de la rueda, en la fase en que esté."""
    ov = estado.get('prensa_overlay')
    if not ov:
        return
    try:
        v, medio = _al_dia(ov), _medio(ov)
        quieto = not estado.get('animaciones', True) or M.LECTURA['quieto']
        ahora = pygame.time.get_ticks()
        navegacion.modal()
        if not _entrada(screen, estado, ov, v, medio, quieto, ahora):
            return
        t = 10_000 if quieto else ahora - v['desde'] if v['desde'] is not None else 0
        _dibujar_rueda(screen, estado, ov, medio, mouse_pos, v, t, quieto)
        if v['desde'] is None:
            _oscurecer(screen, 1 - (ahora - v['aclara']) / 300)
            navegacion.modal()                          # tampoco hay foco sobre la sala a oscuras
        elif not v['adelantado'] and not ov.get('cierre'):
            v['adelantado'] = True
            _adelantar(estado, ov, medio)
    except Exception as e:
        logger.error(f"Error al dibujar la conferencia de prensa: {e}", exc_info=True)


def _dibujar_rueda(screen, estado, ov, medio, mouse_pos, v, t, quieto):
    try:
        M.papel(screen)
        if ov.get('cierre'):
            PP.dibujar(screen, estado, ov, quienes(estado, ov), mouse_pos, t)
            return
        resp = ov.get('respuesta')
        contra = f"{ov.get('club', '')} contra {ov.get('rival', '')}" + (f" ({ov['marcador']})" if ov.get('marcador') else "")
        motivo = prensa.MOTIVO_TEXTO.get(ov.get('motivo'), "")
        fin = R_SALTAR.x - 14 if resp is None else M.R_CABECERA.right - 14
        M.cabecera(screen, "Rueda de prensa", mouse_pos, f"{motivo}. {contra}" if motivo else contra, r_volver=R_SALTAR if resp is None else None,
                   fin_detalle=fin - 240, t_volver="Saltar y quedar mal" if ov.get('grande') else "Saltar")
        _progreso(screen, ov, fin)
        PS.dibujar(screen, estado, ov, medio, t, quieto)
        _letreros(screen, estado, ov, medio)
        globo = None
        if resp is None:
            recuerda = _pregunta(ov).get('recuerda')
            if recuerda:
                _recorte(screen, str(recuerda))
            elif ov.get('declaracion') and not ov.get('i'):
                _tele(screen, estado, ov)
            globo = _pregunta_en_globo(screen, ov, medio)
            _opciones(screen, estado, ov, mouse_pos, v)
        else:
            _respuesta_en_globo(screen, estado, ov)
            _consecuencias(screen, estado, ov, mouse_pos, t)
        v['rect_globo'] = globo
        _ficha_letrero(screen, ov, mouse_pos, v, globo)
    except Exception as e:
        logger.error(f"Error al dibujar la conferencia de prensa: {e}", exc_info=True)
