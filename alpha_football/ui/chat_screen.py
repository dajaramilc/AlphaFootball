# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Chats. OFICINA > NOTIFICACIONES > MENSAJES.
El celular del técnico: a la izquierda, la gente que te escribe (primero quien espera respuesta); a la derecha, la conversación
entera con esa persona en globos de manga y, abajo, lo que puedes contestarle.
Teclado: ↑/↓ persona, Enter = responder o ir, ←/→ respuesta, V = ficha, Supr = borrar el chat, Esc = volver.
"""
from __future__ import annotations

import logging
import math
from datetime import date, timedelta
from typing import Optional

import pygame

from alpha_football import chats as CH, correo as C
from alpha_football.posiciones import texto_puestos
from alpha_football.ui import correo_screen as CS, manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O, rueda

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(24, 66, 416, 630)
ALTO_FILA = 78
VISIBLES = R_LISTA.height // ALTO_FILA
R_TEL = pygame.Rect(462, 66, 794, 628)                       # el celular, con su marco
R_PANTALLA = R_TEL.inflate(-20, -20)
R_TITULO = pygame.Rect(R_PANTALLA.x, R_PANTALLA.y, R_PANTALLA.width, 66)
R_CARA = pygame.Rect(R_TITULO.x + 12, R_TITULO.y + 6, 54, 54)
R_BORRAR = pygame.Rect(R_TITULO.right - 196, R_TITULO.y + 14, 184, 38)
R_PIE = pygame.Rect(R_PANTALLA.x, R_PANTALLA.bottom - 92, R_PANTALLA.width, 92)
R_CONV = pygame.Rect(R_PANTALLA.x, R_TITULO.bottom, R_PANTALLA.width, R_PIE.y - R_TITULO.bottom)
R_ACCION = pygame.Rect(R_PIE.x + 16, R_PIE.y + 24, 330, 50)
R_DIALOGO = pygame.Rect(370, 242, 540, 236)
R_SI = pygame.Rect(R_DIALOGO.x + 24, R_DIALOGO.bottom - 72, 236, 50)
R_NO = pygame.Rect(R_DIALOGO.right - 260, R_DIALOGO.bottom - 72, 236, 50)

ANCHO_GLOBO = 500                                            # lo más ancho del texto de un globo
LETRA = 20
MS_ESCRIBE = 900                                             # lo que tarda en escribir cada globo de su respuesta
PASO_RUEDA, PASO_PAGINA = 60, 340
FONDO, PUNTOS = (240, 236, 226), (214, 207, 192)
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_FRASES: dict = {}


# ════════════════════════════════════════════════════════════ dónde va cada cosa
def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x, R_LISTA.y + i * ALTO_FILA, R_LISTA.width - 20, ALTO_FILA - 8)


ESPERA_ABRIR = 450        # ms


def rects_respuestas(n: int) -> list:
    """Los botones de respuesta, en una sola fila."""
    ancho = (R_PIE.width - 32 - 10 * (n - 1)) // max(1, n)
    return [pygame.Rect(R_PIE.x + 16 + i * (ancho + 10), R_PIE.y + 32, ancho, 46) for i in range(n)]


def abierto(estado: dict, chats: list) -> Optional[dict]:
    """El chat que se está viendo (el primero si el elegido ya no está)."""
    return next((c for c in chats if c['clave'] == estado.get('chat_clave')), chats[0] if chats else None)


def por_decidir(chat: Optional[dict], estado: Optional[dict] = None) -> Optional[dict]:
    """El mensaje pendiente que abriste, o el más nuevo del chat."""
    if not chat:
        return None
    xs = [m for m in reversed(chat['mensajes']) if CH.pendiente(m)]
    return next((m for m in xs if m.get('id') == (estado or {}).get('chat_foco')), xs[0] if xs else None)


def con_accion(estado: dict, chat: Optional[dict]) -> Optional[dict]:
    """El mensaje cuyo botón sale abajo: el que abriste desde Notificaciones o, si no trae, el más nuevo de la temporada."""
    if not chat:
        return None
    xs = [m for m in reversed(chat['mensajes']) if (m.get('accion') or {}).get('pantalla')]
    elegido = next((m for m in xs if m.get('id') == estado.get('chat_foco')), None)
    return elegido or next((m for m in xs if m.get('temporada', 1) == estado.get('temporada', 1)), None)


def quien(estado: dict, chat: dict) -> tuple:
    """(jugador o None, su club, el renglón que va debajo del nombre)."""
    j, mi = CH.jugador_de(estado, chat), estado.get('mi_equipo')
    if j is not None:
        return j, mi, f"{texto_puestos(j)} · {j.overall}"
    if chat['clave'].startswith('jugador:'):
        j, club = O.jugador_llamado(estado, chat['nombre'])
        if club is mi:
            j, club = None, None                # otro jugador con el mismo nombre
        donde = getattr(club, 'nombre', club)
        return j, club, f"Ahora en {donde}" if j is not None and donde else "Ya no juega aquí"
    return None, mi, chat['rol']


# ════════════════════════════════════════════════════════════ lo que se hace
def _elegir(estado: dict, chat: dict) -> None:
    if estado.get('chat_clave') != chat['clave']:
        estado['chat_clave'] = chat['clave']
        estado['chat_opc'] = 0
        for k in ('chat_scroll', 'chat_foco', 'chat_escribe', 'chat_respondido', 'correo_aviso_vis'):
            estado.pop(k, None)
        pend = por_decidir(chat)
        if pend:
            estado['chat_foco'] = pend['id']


def _responder(estado: dict, msg: dict, i: int) -> None:
    from alpha_football import eventos as EV
    if pygame.time.get_ticks() < int(estado.get('chat_desde', 0) or 0):
        return                                               # el doble clic o doble Enter que abrió el chat no contesta
    EV.resolver(estado, msg['id'], i)
    estado['chat_opc'] = 0
    estado.pop('chat_foco', None)
    estado.pop('chat_scroll', None)                          # a lo último
    estado['chat_respondido'] = msg['id']
    estado['nav_seguir'] = 'chat'
    if CH.su_respuesta(msg) and not MC.quieto(estado):
        estado['chat_escribe'] = (msg['id'], pygame.time.get_ticks())


def _ir(estado: dict, msg: dict) -> Optional[str]:
    """El botón del mensaje. Al volver de esa pantalla se llega otra vez a este chat (correo.retorno)."""
    destino = CS._ir(estado, msg)
    if destino:
        estado['volver_chat'] = True
    return destino


def _borrar(estado: dict) -> None:
    chat = next((c for c in CH.lista(estado) if c['clave'] == estado.get('chat_borrar')), None)
    estado.pop('chat_borrar', None)
    if chat:
        CH.borrar(estado, chat)
        estado['nav_seguir'] = 'chat'


def _llegar(estado: dict, chats: list) -> None:
    """Al entrar desde un mensaje o volver de su pantalla: el chat de esa persona, en ese mensaje."""
    estado.pop('volver_chat', None)
    msg_id = estado.pop('correo_volver_id', None)
    if estado.get('correo_canal') == 'mensaje':              # viene de Notificaciones
        estado['correo_canal'] = 'correo'
        msg_id = estado.pop('chat_abrir', msg_id)
        estado['chat_desde'] = pygame.time.get_ticks() + ESPERA_ABRIR
        for k in ('chat_clave', 'chat_borrar'):
            estado.pop(k, None)
    if msg_id is None:
        return
    chat = CH.de_mensaje(chats, msg_id)
    if chat:
        estado.pop('chat_clave', None)
        aviso = estado.get('correo_aviso_vis')
        _elegir(estado, chat)
        estado['chat_foco'] = msg_id
        if aviso:
            estado['correo_aviso_vis'] = aviso
    estado['nav_seguir'] = 'chat'


def _globos_escritos(estado: dict, msg: dict) -> tuple:
    """(cuántos globos de su respuesta ya llegaron, True si sigue escribiendo)."""
    total, marca = len(CH.su_respuesta(msg)), estado.get('chat_escribe')
    if not marca or marca[0] != msg.get('id'):
        return total, False
    n = (pygame.time.get_ticks() - marca[1]) // MS_ESCRIBE
    if n >= total:
        estado.pop('chat_escribe', None)
        return total, False
    return n, True


# ════════════════════════════════════════════════════════════ la conversación, en piezas
def _lineas(t: str, ancho: int, px: int, estilo: str = 'texto') -> list:
    """También parte las palabras que por sí solas son más anchas que el globo."""
    f, ls = M.fuente(px, estilo), []
    for ln in M.lineas(t, ancho, px, estilo, maximo=10000):
        while f.size(ln)[0] > ancho:
            n = len(ln) - 1
            while f.size(ln[:n])[0] > ancho:
                n -= 1
            ls.append(ln[:n])
            ln = ln[n:]
        ls.append(ln)
    return ls


def _pieza_globo(t: str, mio: bool, arriba: str = '') -> dict:
    cabeza = _lineas(arriba, ANCHO_GLOBO, 17, 'negrita') if arriba else []
    ls, f, fc = _lineas(t, ANCHO_GLOBO, LETRA), M.fuente(LETRA), M.fuente(17, 'negrita')
    w = max([f.size(x)[0] for x in ls] + [fc.size(x)[0] for x in cabeza]) + 32
    alto = len(ls) * f.get_linesize() + len(cabeza) * fc.get_linesize() + (4 if cabeza else 0) + 18
    return {'tipo': 'globo', 'mio': mio, 'lineas': ls, 'cabeza': cabeza, 'w': max(56, w), 'h': alto}


def _piezas(estado: dict, chat: dict) -> tuple:
    """([pieza con su 'y'], alto total). Se arma de nuevo solo si algo cambió."""
    escribe = {m['id']: _globos_escritos(estado, m) for m in chat['mensajes'] if (m.get('evento') or {}).get('resuelto') is not None}
    clave = (chat['clave'], tuple((m['id'], id(m), (m.get('evento') or {}).get('resuelto')) for m in chat['mensajes']),
             tuple(escribe.items()), M.LECTURA['texto_grande'])
    guardado = estado.get('_chat_piezas')
    if guardado and guardado[0] == clave:
        return guardado[1], guardado[2]
    piezas, y, dia = [], 14, None

    def poner(p: dict, hueco: int = 7) -> None:
        nonlocal y
        piezas.append(dict(p, y=y, msg=m['id']))
        y += p['h'] + hueco

    for m in chat['mensajes']:
        if C.texto_fecha(m) != dia:
            dia = C.texto_fecha(m)
            poner({'tipo': 'dia', 't': dia, 'h': 28}, 12)
        for i, g in enumerate(CH.globos_de(m)):
            poner(dict(_pieza_globo(g, False, CH.asunto_de(m) if i == 0 else ''), cola=i == 0))
        if m.get('foto') in CH.FOTOS:
            poner({'tipo': 'foto', 'foto': m['foto'], 'h': 156, 'w': 216})
        if m['id'] in escribe:
            llegaron, sigue = escribe[m['id']]
            if CH.mi_respuesta(m):
                y += 6
                poner(dict(_pieza_globo(CH.mi_respuesta(m), True), cola=True), 13)
            for i, g in enumerate(CH.su_respuesta(m)[:llegaron]):
                poner(dict(_pieza_globo(g, False), cola=i == 0))
            if sigue:
                poner({'tipo': 'escribe', 'h': 42, 'w': 180})
            elif CH.resumen(m):
                ls = _lineas(CH.resumen(m), R_CONV.width - 150, 16, 'negrita')
                f = M.fuente(16, 'negrita')
                poner({'tipo': 'resumen', 'lineas': ls, 'h': len(ls) * f.get_linesize() + 10, 'w': max(f.size(x)[0] for x in ls) + 30})
        y += 9
    estado['_chat_piezas'] = (clave, piezas, y)
    if estado.get('chat_respondido') is not None:
        # Si contestaste un mensaje viejo, sigue su respuesta mientras aparecen los globos.
        finales = [p['y'] + p['h'] for p in piezas if p['msg'] == estado['chat_respondido']]
        if finales:
            estado['chat_scroll'] = max(0, finales[-1] + 16 - R_CONV.height)
        if not estado.get('chat_escribe'):
            estado.pop('chat_respondido', None)
    return piezas, y


def _desplazar(estado: dict, piezas: list, total: int) -> int:
    """Cuántos píxeles de la conversación quedan por encima. Sin mover nada, se ve lo último; si abriste un mensaje viejo, ese."""
    tope = max(0, total - R_CONV.height)
    if 'chat_scroll' not in estado and estado.get('chat_foco') is not None:
        arriba = next((p['y'] for p in piezas if p['msg'] == estado['chat_foco']), tope)
        estado['chat_scroll'] = max(0, arriba - 14)
    v = estado.get('chat_scroll')
    if v is None or v >= tope:
        estado['chat_scroll'] = None                         # pegado al final: lo nuevo se ve solo
        return tope
    return max(0, int(v))


def _mover(estado: dict, cuanto: int) -> None:
    _clave, piezas, total = estado.get('_chat_piezas') or (None, [], 0)
    estado['chat_scroll'] = max(0, _desplazar(estado, piezas, total) + cuanto)


# ════════════════════════════════════════════════════════════ dibujo
def _globo(screen, r: pygame.Rect, mio: bool, cola: bool = False) -> None:
    """Un globo de manga: el suyo en papel con filo, el tuyo en tinta."""
    pygame.draw.rect(screen, PUNTOS, r.move(3, 4), border_radius=16)
    if mio:
        pygame.draw.rect(screen, M.TINTA, r, border_radius=16)
        if cola:
            pygame.draw.polygon(screen, M.TINTA, [(r.right - 20, r.y), (r.right + 13, r.y), (r.right - 1, r.y + 20)])
        return
    pygame.draw.rect(screen, M.PAPEL, r, border_radius=16)
    pygame.draw.rect(screen, M.TINTA, r, 3, border_radius=16)
    if cola:
        pygame.draw.polygon(screen, M.PAPEL, [(r.x + 24, r.y + 1), (r.x - 12, r.y + 1), (r.x + 3, r.y + 20), (r.x + 12, r.y + 20)])
        pygame.draw.line(screen, M.TINTA, (r.x - 13, r.y + 1), (r.x + 24, r.y + 1), 3)
        pygame.draw.line(screen, M.TINTA, (r.x - 13, r.y + 1), (r.x + 1, r.y + 20), 3)


def foto(screen, cual: str, r: pygame.Rect) -> None:
    """La foto que te mandó, en tinta sobre una trama."""
    def crear():
        k = 3
        s = pygame.Surface((192 * k, 132 * k))
        s.fill(M.TONO)

        def pl(pts, color=M.PAPEL, filo=4):
            q = [(a * k, b * k) for a, b in pts]
            pygame.draw.polygon(s, color, q)
            if filo:
                pygame.draw.polygon(s, M.TINTA, q, filo * k)

        def ov(x, y, w, h, color=M.PAPEL, filo=4):
            pygame.draw.ellipse(s, color, (x * k, y * k, w * k, h * k))
            if filo:
                pygame.draw.ellipse(s, M.TINTA, (x * k, y * k, w * k, h * k), filo * k)

        def ln(*pts, g=4, color=M.TINTA):
            pygame.draw.lines(s, color, False, [(a * k, b * k) for a, b in pts], g * k)
            for a, b in pts:
                pygame.draw.circle(s, color, (a * k, b * k), g * k // 2)

        def suelo(y, color=M.PAPEL):
            pygame.draw.rect(s, color, (0, y * k, 192 * k, 132 * k))
            ln((0, y), (192, y), g=3)

        if cual == 'pelota':
            suelo(98)
            ov(56, 102, 84, 12, M.PISTA, 0)
            ov(56, 24, 84, 84)
            c, pts = (98, 66), [(15 * math.sin(i * math.tau / 5), -15 * math.cos(i * math.tau / 5)) for i in range(5)]
            pl([(c[0] + x, c[1] + y) for x, y in pts], M.TINTA, 0)
            for x, y in pts:
                ln((c[0] + x, c[1] + y), (c[0] + x * 2.7, c[1] + y * 2.7), g=3)
            for i in range(3):
                ln((14, 42 + i * 18), (42 - i * 6, 42 + i * 18), g=3)
        elif cual == 'perro':
            suelo(104)
            pl([(70, 118), (76, 78), (116, 78), (122, 118)])
            ov(60, 22, 72, 66)
            ov(46, 24, 26, 52, M.TINTA)
            ov(120, 24, 26, 52, M.TINTA)
            ov(80, 54, 32, 28)
            ov(89, 54, 14, 10, M.TINTA)
            for x in (78, 106):
                ov(x, 40, 9, 11, M.TINTA)
            pl([(92, 76), (102, 76), (101, 92), (93, 92)], M.ROJO, 3)
        elif cual == 'comida':
            suelo(100)
            ov(30, 84, 132, 30)
            pl([(50, 92), (142, 92), (134, 104), (58, 104)], M.PISTA)
            ov(46, 72, 100, 18, M.TINTA)
            pl([(44, 70), (148, 70), (140, 79), (126, 71), (110, 80), (94, 71), (78, 80), (62, 71), (52, 79)], M.ROJO, 3)
            s.set_clip((0, 0, 192 * k, 70 * k))
            ov(46, 26, 100, 84)
            s.set_clip(None)
            ln((46, 69), (146, 69))
            for x, y in ((72, 48), (94, 38), (116, 48), (86, 56), (106, 57)):
                ln((x, y), (x + 5, y + 2), g=3)
        elif cual == 'botin':
            suelo(104)
            for x in (48, 66, 108, 126, 142):
                pl([(x, 92), (x + 10, 92), (x + 7, 106), (x + 3, 106)], M.TINTA, 0)
            pl([(40, 34), (78, 30), (90, 54), (128, 66), (152, 78), (154, 94), (40, 94)], M.TINTA)
            pl([(40, 34), (78, 30), (82, 40), (41, 46)], M.PAPEL)
            pl([(62, 90), (82, 56), (92, 61), (76, 90)], M.ROJO, 0)
            for x in (92, 104, 116):
                ln((x, 55 + (x - 92) * .36), (x - 7, 68 + (x - 92) * .36), g=3, color=M.PAPEL)
        elif cual == 'camiseta':
            pl([(66, 18), (84, 26), (108, 26), (126, 18), (160, 42), (144, 64), (130, 56), (130, 118), (62, 118), (62, 56), (48, 64), (32, 42)])
            pl([(62, 56), (62, 50), (130, 50), (130, 56), (130, 72), (62, 72)], M.ROJO, 0)
            ln((62, 56), (62, 118))
            ln((130, 56), (130, 118))
            ln((84, 26), (96, 36), (108, 26))
        elif cual == 'avion':
            for x, y in ((8, 24), (126, 90)):
                ov(x, y, 40, 18, filo=0)
                ov(x + 16, y - 9, 30, 24, filo=0)
            pl([(88, 62), (62, 16), (78, 14), (118, 54)])
            pl([(22, 74), (16, 42), (30, 40), (46, 62)], M.ROJO)
            pl([(22, 74), (40, 62), (140, 46), (164, 50), (172, 58), (160, 68), (60, 86), (30, 84)])
            pl([(84, 72), (118, 66), (96, 112), (80, 114)], M.TINTA)
            for x in range(70, 142, 14):
                ov(x, 62 - (x - 70) * .14, 6, 7, M.TINTA, 0)
        elif cual == 'playa':
            ov(126, 12, 40, 40, M.ROJO)
            pygame.draw.rect(s, M.PISTA, (0, 66 * k, 192 * k, 30 * k))
            for y in (74, 84):
                ln(*[(x, y + (3 if x // 12 % 2 else -2)) for x in range(0, 193, 12)], g=2)
            suelo(94)
            ln((58, 118), (64, 84), (78, 46), g=8)
            for a, b, c_, d in ((40, 26, 18, 48), (66, 18, 42, 10), (100, 20, 120, 26), (104, 42, 120, 66), (62, 56, 54, 76)):
                pl([(78, 44), (a, b), (c_, d), ((a + 78) / 2, (b + 44) / 2 + 9)], M.TINTA, 2)
            pl([(112, 112), (150, 100), (170, 106), (132, 120)], M.PAPEL, 3)
        else:                                                # meme: el que se ríe solo
            for i in range(14):
                a = i * math.tau / 14
                ln((96 + 64 * math.cos(a), 66 + 56 * math.sin(a)), (96 + 130 * math.cos(a), 66 + 110 * math.sin(a)), g=2)
            ov(50, 16, 92, 98)
            for x in (64, 104):
                ln((x, 54), (x + 12, 44), (x + 24, 54), g=5)
            pl([(66, 68), (126, 68), (118, 94), (96, 102), (74, 94)], M.TINTA)
            pl([(70, 70), (122, 70), (120, 78), (72, 78)], M.PAPEL, 0)
            ov(40, 58, 15, 22, M.PAPEL, 3)
            ov(138, 58, 15, 22, M.PAPEL, 3)
        return pygame.transform.smoothscale(s, (192, 132))
    q = pygame.Rect(0, 0, 192, 132)
    q.center = r.center
    screen.blit(M.capa(('foto de chat', cual), crear), q)
    pygame.draw.rect(screen, M.TINTA, q, 2)


def _dibujar_pieza(screen, p: dict, y: int) -> None:
    if p['tipo'] == 'dia':
        f = M.fuente(16, 'negrita')
        r = pygame.Rect(0, y, f.size(p['t'])[0] + 28, p['h'])
        r.centerx = R_CONV.centerx
        pygame.draw.rect(screen, PUNTOS, r, border_radius=12)
        M.texto(screen, p['t'], r.center, 16, 'negrita', M.TINTA, 'center')
        return
    if p['tipo'] == 'resumen':
        r = pygame.Rect(R_CONV.x + 52, y, p['w'], p['h'])
        pygame.draw.rect(screen, FONDO, r)
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 5, r.height))
        paso = M.fuente(16, 'negrita').get_linesize()
        for i, t in enumerate(p['lineas']):
            M.texto(screen, t, (r.x + 16, r.y + 5 + i * paso), 16, 'negrita', O.CAFE)
        return
    mio = p.get('mio', False)
    r = pygame.Rect(R_CONV.x + 24, y, p['w'], p['h'])
    if mio:
        r.right = R_CONV.right - 34
    _globo(screen, r, mio, p.get('cola', p['tipo'] == 'escribe'))
    if p['tipo'] == 'foto':
        foto(screen, p['foto'], r)
    elif p['tipo'] == 'escribe':
        t = pygame.time.get_ticks() / 160
        for i in range(3):
            pygame.draw.circle(screen, M.TINTA, (r.x + 22 + i * 15, r.centery + round(4 * math.sin(t - i))), 4)
        M.texto(screen, "escribiendo…", (r.x + 66, r.centery), 16, 'negrita', M.GRIS, 'midleft', 106, MC.minimo())
    else:
        ty = r.y + 9
        for t in p['cabeza']:
            M.texto(screen, t, (r.x + 16, ty), 17, 'negrita', M.ROJO)
            ty += M.fuente(17, 'negrita').get_linesize()
        ty += 4 if p['cabeza'] else 0
        for t in p['lineas']:
            M.texto(screen, t, (r.x + 16, ty), LETRA, 'texto', M.PAPEL if mio else M.TINTA)
            ty += M.fuente(LETRA).get_linesize()


def _dibujar_conversacion(screen, estado: dict, chat: dict) -> None:
    piezas, total = _piezas(estado, chat)
    desde = _desplazar(estado, piezas, total)
    base = R_CONV.y - desde + max(0, R_CONV.height - total)        # lo corto se pega abajo, como en cualquier chat
    antes = screen.get_clip()
    screen.set_clip(R_CONV.clip(antes))
    for p in piezas:
        y = base + p['y']
        if y + p['h'] > R_CONV.y and y < R_CONV.bottom:
            _dibujar_pieza(screen, p, y)
    screen.set_clip(antes)
    M.deslizador(screen, (R_CONV.right - 10, R_CONV.y + 6, 6, R_CONV.height - 12), desde, R_CONV.height, total, R_CONV,
                 lambda v: estado.__setitem__('chat_scroll', v), PASO_RUEDA)


def _celular(screen) -> None:
    """El aparato: marco de tinta, botones al costado y la pantalla con su trama."""
    def crear():
        s = pygame.Surface((R_TEL.width + 14, R_TEL.height + 8), pygame.SRCALPHA)
        r = pygame.Rect(4, 0, *R_TEL.size)
        pygame.draw.rect(s, O.SOMBRA, r.move(6, 7), border_radius=30)
        for y, h in ((110, 54), (176, 54)):
            pygame.draw.rect(s, M.TINTA, (0, y, 12, h), border_radius=4)
        pygame.draw.rect(s, M.TINTA, r, border_radius=30)
        pygame.draw.rect(s, M.APAGADO, r.inflate(-8, -8), 2, border_radius=26)
        q = R_PANTALLA.move(4 - R_TEL.x, -R_TEL.y)
        pygame.draw.rect(s, FONDO, q)
        M.trama(s, q, None, 10, 1.4, PUNTOS)
        return s
    screen.blit(M.capa(('celular', R_TEL.size), crear), (R_TEL.x - 4, R_TEL.y))


def retrato(screen, r: pygame.Rect, estado: dict, chat: dict, j, club) -> None:
    """La cara del jugador o del presidente; de los demás, su letra."""
    from alpha_football.ui import laminas as L
    if chat['clave'].startswith('jugador:'):
        MC.cara(screen, r, estado, j, club if not isinstance(club, str) else None, 1.5)
    elif chat['clave'] == 'presidente':
        O.persona(screen, r, L.presidente(estado), MC.color_club(estado.get('mi_equipo')))
    else:
        pygame.draw.rect(screen, M.TINTA, r)
        M.trama(screen, r, [(r.width, 0), (r.width, r.height), (0, r.height)], 6, 1.4, M.APAGADO)
        nombre = chat['nombre'].split()
        letra = (nombre[-1] if nombre and nombre[0].lower() in ('el', 'la', 'los', 'las') else chat['nombre'] or '?')[:1].upper()
        M.texto(screen, letra, (r.centerx, r.centery + 3), round(r.height * .8), 'titulo', M.PAPEL, 'center')
    pygame.draw.rect(screen, M.TINTA, r, 2)


def _cuando(estado: dict, m: dict) -> str:
    """«Hoy», «Ayer», «15 ago» o, de otro año, «15 ago 26»."""
    try:
        d, hoy = date.fromisoformat(str(m['fecha'])), date.fromisoformat(str(C._hoy_iso(estado)))
    except (KeyError, ValueError):
        return C.texto_fecha(m)
    if d == hoy:
        return "Hoy"
    return "Ayer" if d == hoy - timedelta(days=1) else f"{d.day} {MESES[d.month - 1]}" + (f" {d.year % 100}" if d.year != hoy.year else "")


def _frase_corta(m: dict, ancho: int) -> list:
    """Lo último que se dijo, en dos renglones y sin cortarlo: si no cabe entero, su última frase o el asunto."""
    t, mio = CH.ultima_frase(m)
    minimo = MC.minimo()
    clave = (t, mio, str(m.get('asunto')), ancho, minimo)
    if clave not in _FRASES:
        if len(_FRASES) > 400:
            _FRASES.clear()
        frases = [x.strip() for x in t.replace('? ', '?|').replace('! ', '!|').replace('. ', '.|').split('|')]
        opciones = [("Tú: " if mio else "") + x for x in [t] + [f for f in reversed(frases) if len(f) > 11]]
        opciones += [x.strip() for x in reversed(t.split(',')) if len(x) > 11]
        pares = [M.lineas_que_caben(x, ancho, 16, 'texto', 2, minimo) for x in opciones]
        f = M.fuente(minimo, 'texto')
        ultimas = M.lineas(t, ancho, minimo, maximo=10000)[-2:]
        ultimas = [ln for ln in ultimas if f.size(ln)[0] <= ancho]
        _FRASES[clave] = next((p for p in pares if not p[0][-1].endswith('…') and
                               all(M.fuente(p[1]).size(ln)[0] <= ancho for ln in p[0])),
                              (ultimas or ["Mensaje largo"], minimo))
    return _FRASES[clave]


def _dibujar_fila(screen, estado: dict, chat: dict, r: pygame.Rect, elegido: bool, encima: bool) -> None:
    ultimo = chat['mensajes'][-1]
    O.tira(screen, r, elegido, encima, O.CREMA if chat['sin_leer'] or chat['espera'] else O.HUESO, 14)
    if chat['espera']:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 6, r.height))
    j, club, _rol = quien(estado, chat)
    retrato(screen, pygame.Rect(r.x + 14, r.y + 9, 52, 52), estado, chat, j, club)
    if chat['sin_leer']:
        M.punto(screen, (r.x + 66, r.y + 11), chat['sin_leer'])
    x, fin = r.x + 82, r.right - 10
    d = M.texto(screen, _cuando(estado, ultimo), (fin, r.y + 17), 15, 'texto', O.CAFE, 'midright', 90, MC.minimo())
    MC.nombre(screen, chat['nombre'], (x, r.y + 17), 19, 'negrita', M.TINTA, 'midleft', d.x - x - 8, MC.minimo())
    if chat['espera']:
        d = M.etiqueta(screen, "Responde", (fin, r.y + 35), 14, M.ROJO, 'topright')
        fin = d.x - 8
    ls, px = _frase_corta(ultimo, fin - x)
    for i, t in enumerate(ls):
        M.texto(screen, t, (x, r.y + (48 if len(ls) == 1 else 39) + i * 18), px, 'texto', O.CAFE, 'midleft', fin - x + 4, MC.minimo())


def _dibujar_lista(screen, estado: dict, chats: list, sel: int, inicio: int, der, mouse_pos) -> None:
    M.deslizador(screen, (R_LISTA.right - 6, R_LISTA.y, 6, VISIBLES * ALTO_FILA - 8), inicio, VISIBLES, len(chats), R_LISTA,
                 lambda v: estado.__setitem__('chat_inicio', v))
    for i, chat in enumerate(chats[inicio:inicio + VISIBLES]):
        r = rect_fila(i)
        navegacion.fila(r, 'chat', inicio + i, sel, len(chats), enter=True, der=der)
        _dibujar_fila(screen, estado, chat, r, inicio + i == sel, r.collidepoint(mouse_pos))


def _dibujar_titulo(screen, estado: dict, chat: dict, mouse_pos) -> None:
    """La barra de arriba del celular: con quién hablas."""
    pygame.draw.rect(screen, M.TINTA, R_TITULO)
    j, club, rol = quien(estado, chat)
    retrato(screen, R_CARA, estado, chat, j, club)
    pygame.draw.rect(screen, M.ROJO if j is not None and R_CARA.collidepoint(mouse_pos) else M.PAPEL, R_CARA, 2)
    x = R_CARA.right + 16
    if j is not None:
        navegacion.registrar(R_CARA, "Ficha")
        rol = f"{rol} · Ficha (V)"
    MC.nombre(screen, chat['nombre'], (x, R_TITULO.y + 25), 28, 'titulo', M.PAPEL, 'midleft', R_BORRAR.x - x - 16)
    M.texto(screen, rol, (x, R_TITULO.y + 49), 16, 'texto', M.GRIS_CLARO, 'midleft', R_BORRAR.x - x - 16, MC.minimo())
    M.boton(screen, R_BORRAR, "BORRAR CHAT (Supr)", R_BORRAR.collidepoint(mouse_pos), px=16)


def _dibujar_pie(screen, estado: dict, chat: dict, opc: int, mouse_pos) -> None:
    """Lo que puedes contestar, el botón que lleva a resolverlo o la caja de texto en descanso."""
    pygame.draw.rect(screen, M.PAPEL, R_PIE)
    pygame.draw.line(screen, M.TINTA, R_PIE.topleft, (R_PIE.right - 1, R_PIE.y), 3)
    pend = por_decidir(chat, estado)
    if pend:
        opciones = pend['evento']['opciones']
        M.texto(screen, "¿Qué le contestas?", (R_PIE.x + 16, R_PIE.y + 18), 18, 'negrita', M.ROJO, 'midleft')
        M.texto(screen, "Espera tu respuesta hasta el final de la temporada.", (R_PIE.right - 16, R_PIE.y + 18), 16, 'texto', O.CAFE, 'midright')
        for i, r in enumerate(rects_respuestas(len(opciones))):
            M.boton(screen, r, str(opciones[i]), r.collidepoint(mouse_pos), marcado=i == opc, px=18)
            navegacion.registrar(r, al_enfocar=lambda i=i: estado.__setitem__('chat_opc', i))
        return
    m = con_accion(estado, chat)
    aviso = estado.get('correo_aviso_vis')
    if m:
        M.boton(screen, R_ACCION, m['accion'].get('texto', 'IR'), R_ACCION.collidepoint(mouse_pos), principal=True)
        malo = bool(aviso and aviso[0] == m.get('id') and aviso[1])
        t = str(aviso[1]) if malo else "Esto se arregla en persona."
        x = R_ACCION.right + 18
        ls, px = M.lineas_que_caben(t, R_PIE.right - x - 16, 18, 'negrita', 3, MC.minimo())
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (x, R_ACCION.centery + round((i - (len(ls) - 1) / 2) * 20)), px, 'negrita', M.ROJO if malo else O.CAFE, 'midleft')
        return
    r = pygame.Rect(R_PIE.x + 16, R_PIE.y + 24, R_PIE.width - 32, 46)
    pygame.draw.rect(screen, O.HUESO, r, border_radius=22)
    pygame.draw.rect(screen, M.TINTA, r, 2, border_radius=22)
    M.texto(screen, "Nada que contestar. Un pulgar arriba mental y a otra cosa.", (r.x + 22, r.centery), 18, 'texto', O.CAFE, 'midleft', r.width - 44)


def _dibujar_dialogo(screen, estado: dict, chat: dict, mouse_pos) -> None:
    libre = M.ventana(screen, R_DIALOGO, "¿Borrar el chat?")
    t = f"Se va toda la conversación con {chat['nombre']}."
    t += " Lo que esperaba respuesta se decide solo." if chat['espera'] else " No hay papelera."
    ls, px = M.lineas_que_caben(t, libre.width, 20, 'texto', 3, MC.minimo())
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (libre.x, libre.y + 12 + i * 26), px, 'texto', M.TINTA, 'midleft')
    M.boton(screen, R_SI, "BORRAR", R_SI.collidepoint(mouse_pos))
    M.boton(screen, R_NO, "CANCELAR (Esc)", R_NO.collidepoint(mouse_pos), principal=True)


def _dibujar_vacia(screen, mouse_pos) -> None:
    """Sin un solo mensaje."""
    for i, t in enumerate(("El que pide minutos", "El que pide aumento", "El que manda memes", "El presidente, a las dos de la mañana")):
        q = O.hueco(screen, rect_fila(i))
        pygame.draw.circle(screen, O.SOMBRA, (q.x + 40, q.centery), 24)
        M.texto(screen, "?", (q.x + 40, q.centery + 3), 36, 'titulo', O.CREMA, 'center')
        M.texto(screen, t, (q.x + 82, q.centery), 20, 'negrita', M.TINTA, 'midleft', q.width - 96, MC.minimo())
    _celular(screen)
    pygame.draw.rect(screen, M.TINTA, R_TITULO)
    M.texto(screen, "Sin conversaciones", (R_TITULO.x + 24, R_TITULO.centery + 2), 30, 'titulo', M.PAPEL, 'midleft')
    r = pygame.Rect(R_CONV.x + 60, R_CONV.y + 84, 560, 128)
    _globo(screen, r, False, True)
    M.texto(screen, "Cero mensajes.", (r.x + 30, r.y + 46), 50, 'titulo', M.TINTA, 'midleft')
    M.texto(screen, "Ni el grupo de la familia da los buenos días.", (r.x + 30, r.y + 94), 22, 'texto', M.TINTA, 'midleft', r.width - 60)
    q = pygame.Rect(0, r.bottom + 34, 380, 52)
    q.right = R_CONV.right - 60
    _globo(screen, q, True, True)
    M.texto(screen, "Avanzo el día y ya escribirá alguien.", q.center, 20, 'texto', M.PAPEL, 'center', q.width - 30)
    pygame.draw.rect(screen, M.PAPEL, R_PIE)
    pygame.draw.line(screen, M.TINTA, R_PIE.topleft, (R_PIE.right - 1, R_PIE.y), 3)
    M.boton(screen, R_ACCION, "IR AL CALENDARIO", R_ACCION.collidepoint(mouse_pos), principal=True)


# ════════════════════════════════════════════════════════════ la pantalla
def _atender_dialogo(estado: dict, eventos: list) -> Optional[str]:
    """Con la pregunta de borrar encima, todo es para ella."""
    for ev in eventos:
        if ev.type == pygame.QUIT:
            return 'menu'
        clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else (0, 0)
        tecla = ev.key if ev.type == pygame.KEYDOWN else None
        if R_SI.collidepoint(clic):
            _borrar(estado)
            break
        if R_NO.collidepoint(clic) or tecla in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            estado.pop('chat_borrar', None)
            break
    return None


def _tecla(estado: dict, ev, chats: list, chat: Optional[dict]) -> Optional[str]:
    """Una tecla. Devuelve la pantalla a la que lleva, si lleva."""
    if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
        return 'notificaciones_screen'
    enter = ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
    if chat is None:
        return 'calendario_screen' if enter else None
    if ev.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
        _mover(estado, PASO_PAGINA if ev.key == pygame.K_PAGEDOWN else -PASO_PAGINA)
        return None
    if ev.key == pygame.K_v:
        MC.abrir_ficha(estado, *quien(estado, chat)[:2])
        return None
    if ev.key == pygame.K_DELETE:
        estado['chat_borrar'] = chat['clave']
        return None
    if ev.key in navegacion.FLECHAS and not estado.get('nav_raton') and not (navegacion.enfocado() or {'fila': 1}).get('fila'):
        return None                                          # el foco está en un botón: la flecha no cambia de chat por debajo
    pend = por_decidir(chat, estado)
    if ev.key in (pygame.K_UP, pygame.K_DOWN):
        i = chats.index(chat) + (1 if ev.key == pygame.K_DOWN else -1)
        _elegir(estado, chats[max(0, min(len(chats) - 1, i))])
    elif pend and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
        opc = int(estado.get('chat_opc', 0) or 0) + (1 if ev.key == pygame.K_RIGHT else -1)
        estado['chat_opc'] = max(0, min(len(pend['evento']['opciones']) - 1, opc))
    elif pend and enter:
        _responder(estado, pend, int(estado.get('chat_opc', 0) or 0))
    elif enter and con_accion(estado, chat):
        return _ir(estado, con_accion(estado, chat))
    return None


def _clic(estado: dict, pos: tuple, chats: list, chat: Optional[dict]) -> Optional[str]:
    if pygame.Rect(M.R_VOLVER).collidepoint(pos):
        return 'notificaciones_screen'
    if chat is None:
        return 'calendario_screen' if R_ACCION.collidepoint(pos) else None
    inicio = int(estado.get('chat_inicio', 0) or 0)
    for i, c in enumerate(chats[inicio:inicio + VISIBLES]):
        if rect_fila(i).collidepoint(pos):
            _elegir(estado, c)
            return None
    if R_CARA.collidepoint(pos):
        MC.abrir_ficha(estado, *quien(estado, chat)[:2])
    elif R_BORRAR.collidepoint(pos):
        estado['chat_borrar'] = chat['clave']
    pend = por_decidir(chat, estado)
    if pend:
        for i, r in enumerate(rects_respuestas(len(pend['evento']['opciones']))):
            if r.collidepoint(pos):
                _responder(estado, pend, i)
                break
    elif con_accion(estado, chat) and R_ACCION.collidepoint(pos):
        return _ir(estado, con_accion(estado, chat))
    return None


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        chats = CH.lista(estado)
        _llegar(estado, chats)
        eventos = pygame.event.get()
        if estado.get('ficha_mercado'):                      # la ficha abierta se queda con todo
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        if estado.get('chat_borrar'):
            if _atender_dialogo(estado, eventos):
                return 'menu'
            eventos = []
            chats = CH.lista(estado)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            chat, destino = abierto(estado, chats), None
            pend = por_decidir(chat, estado)
            if ev.type == pygame.KEYDOWN:
                destino = _tecla(estado, ev, chats, chat)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                destino = _clic(estado, ev.pos, chats, chat)
            if destino:
                return destino
            if estado.get('chat_borrar') or estado.get('ficha_mercado'):
                break
            chats = CH.lista(estado)                         # al responder cambia el orden
            if pend and not CH.pendiente(pend):
                break                                        # el doble clic no contesta otro mensaje
        chat, mouse_pos = abierto(estado, chats), pygame.mouse.get_pos()

        mundo.fondo(screen, O.SECCION)
        if chat is not None:
            _elegir(estado, chat)
            CH.leer(chat)
        nuevos, esperan = sum(c['sin_leer'] for c in chats), sum(c['espera'] for c in chats)
        detalle = f"{len(chats)} chat{'s' if len(chats) != 1 else ''}" + (f", {esperan} por responder" if esperan else "") + \
            (f", {nuevos} sin leer" if nuevos else "") if chats else ""
        mundo.cabecera(screen, O.SECCION, "Mensajes", mouse_pos, detalle, estado.get('mi_equipo'))
        if chat is None:
            _dibujar_vacia(screen, mouse_pos)
            return None
        sel, pend = chats.index(chat), por_decidir(chat, estado)
        opc = estado['chat_opc'] = max(0, min(int(estado.get('chat_opc', 0) or 0), len(pend['evento']['opciones']) - 1)) if pend else 0
        inicio = rueda.seguir(estado, 'chat_inicio', sel, VISIBLES, len(chats))
        der = rects_respuestas(len(pend['evento']['opciones']))[opc] if pend else R_ACCION if con_accion(estado, chat) else R_BORRAR
        _celular(screen)
        _dibujar_conversacion(screen, estado, chat)
        _dibujar_titulo(screen, estado, chat, mouse_pos)
        _dibujar_pie(screen, estado, chat, opc, mouse_pos)
        _dibujar_lista(screen, estado, chats, sel, inicio, der, mouse_pos)
        if estado.get('chat_borrar'):
            _dibujar_dialogo(screen, estado, chat, mouse_pos)
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en chat_screen: {e}", exc_info=True)
        return 'league_screen'
