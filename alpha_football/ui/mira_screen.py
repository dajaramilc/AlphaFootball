# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — NEGOCIACIONES > EN LA MIRA (Pygame)
Todo lo que se mueve en tu mercado, en una sola lista: las ofertas que te llegan, los tratos que tienes abiertos (con lo último que se
dijo), lo que ya se firmó y lo que se cayó. A la derecha, el elegido y lo que puedes hacer con él sin salir de aquí. Tus favoritos son una
sección más, con su propio tablero (favoritos_screen).
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import negociacion as N, tratos
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, ofertas_screen as OF, rueda

logger = logging.getLogger(__name__)

SECCIONES = [('todo', "Todo", 106), ('favoritos', "Favoritos", 154), ('recibidas', "Recibidas", 152), ('enviadas', "Enviadas", 146),
             ('concretadas', "Concretadas", 176), ('caidas', "Caídas", 124)]
R_VOLVER = pygame.Rect(M.R_VOLVER)
R_LISTA = pygame.Rect(24, 164, 764, 532)
R_FICHA = pygame.Rect(808, 164, 448, 532)
R_FOTO = pygame.Rect(R_FICHA.x, R_FICHA.y, 176, 190)
FILAS_VISIBLES = 6
R_BUSCAR = pygame.Rect(48, 420, 320, 52)
VACIOS = {
    'todo': ("Aquí no se mueve ni el correo", "Las ofertas que te lleguen y los fichajes que negocies se juntan en esta lista."),
    'recibidas': ("Nadie pregunta por los tuyos", "Cuando un club quiera a uno de tus jugadores, sale aquí."),
    'enviadas': ("No le has ofrecido nada a nadie", "Haz una oferta y podrás seguirla desde aquí, aunque la dejes a medias."),
    'concretadas': ("Esta temporada no se ha firmado nada", "Fichajes, ventas, préstamos y renovaciones quedan aquí."),
    'caidas': ("Ningún trato roto. Por ahora", "Los que se caigan quedan aquí por si quieres volver a intentarlo."),
}


# ════════════════════════════════════════════════════════════ las secciones (también las usa favoritos_screen)
def rects_secciones() -> dict:
    r, x = {}, 24
    for clave, _t, w in SECCIONES:
        r[clave] = pygame.Rect(x, 116, w, 36)
        x += w + 6
    return r


def cuentas(estado: dict) -> dict:
    v = _datos(estado)
    return {**{k: len(v[k]) for k in ('todo', 'recibidas', 'enviadas', 'concretadas', 'caidas')}, 'favoritos': len(N._favs(estado))}


def ir_a(estado: dict, clave: str, actual: str) -> Optional[str]:
    """Cambia de sección. Devuelve la pantalla si es otra."""
    if clave == 'favoritos':
        return 'favoritos_screen' if actual != 'favoritos_screen' else None
    if estado.get('mira_sec') != clave:
        estado.update(mira_sec=clave, mira_sel=0, mira_ini=0)
    return 'mira_screen' if actual != 'mira_screen' else None


def mostrar(estado: dict, jugador: Optional[str]) -> None:
    """Llega desde un correo: toda la lista, con el trato de ese jugador elegido."""
    estado.pop('_mira_datos', None)
    filas = _datos(estado)['todo']
    sel = next((i for i, x in enumerate(filas) if x['nombre'] == jugador), 0)
    estado.update(mira_sec='todo', mira_sel=sel, mira_ini=sel)


def seccion_pedida(ev) -> Optional[str]:
    """La sección que pide un clic o una tecla del 1 al 6."""
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        return next((c for c, r in rects_secciones().items() if r.collidepoint(ev.pos)), None)
    if ev.type == pygame.KEYDOWN and pygame.K_1 <= ev.key < pygame.K_1 + len(SECCIONES):
        return SECCIONES[ev.key - pygame.K_1][0]
    return None


def dibujar_secciones(screen, estado: dict, actual: str, mouse_pos) -> None:
    n = cuentas(estado)
    for (clave, t, _w), r in zip(SECCIONES, rects_secciones().values()):
        M.boton(screen, r, f"{t} {n[clave]}" if n[clave] else t, r.collidepoint(mouse_pos), marcado=clave == actual, px=19)


# ════════════════════════════════════════════════════════════ qué hay en la lista
def _club(estado: dict, nombre):
    from alpha_football.traspasos_pendientes import _club as club
    mi = estado.get('mi_equipo')
    return mi if nombre and nombre == getattr(mi, 'nombre', None) else club(estado, nombre) if nombre else None


def _por_nombre(club, nombre: str):
    return next((j for j in getattr(club, 'jugadores', []) or [] if j.nombre_completo == nombre), None)


def _recibida(estado: dict, of: dict) -> dict:
    pr, piensa = of.get('prestamo'), OF._en_analisis(of)
    return {'tipo': 'recibida', 'ref': of, 'j': of['jugador'], 'nombre': of['jugador'].nombre_completo, 'de': estado.get('mi_equipo'), 'a': of['comprador'],
            'club': of['comprador'].nombre, 'que': "Lo quiere a préstamo" if pr else "Lo quiere comprar",
            'cifra': f"{pr['meses']} meses" if pr else MC.M_dinero(of.get('monto', 0)),
            'como': "Lo están pensando" if piensa else "Te toca responder", 'toca': not piensa,
            'nota': f"Pediste más: responden {tratos.texto_espera(of.get('contra'))}." if piensa else OF.texto_vence(estado) + "."}


def _enviada(estado: dict, t: dict) -> dict:
    j, club = tratos.ubicar(estado, t)
    renueva, espera, m, mi = t['modo'] == 'renovar', t['estado'] == 'espera', t['memo'], estado.get('mi_equipo')
    paso = "Renovación" if renueva else "Préstamo" if t['modo'] == 'prestamo' else "Contrato con el jugador" if t['etapa'] == 'jugador' else "Oferta al club"
    cifra = f"Pagas {m.get('pct', 0)}%" if t['modo'] == 'prestamo' else MC.M_dinero(m.get('salario' if renueva or t.get('club_id') is None else 'monto', 0) or 0)
    if espera:
        nota = f"{'El jugador' if t['etapa'] == 'jugador' else 'El club'} responde {tratos.texto_espera(tratos.pendiente(estado, t))}."
    else:
        nota = t['nota'] or ("El club aceptó. Falta el contrato con el jugador." if t['etapa'] == 'jugador' and not renueva and t.get('club_id') is not None
                             else "La dejaste a medias.")
    return {'tipo': 'enviada', 'ref': t, 'j': j, 'nombre': t['jugador'], 'de': club or (mi if renueva else None), 'a': mi, 'club': t['club'] or ("Tu plantilla" if renueva else "Agente libre"),
            'que': paso, 'cifra': cifra, 'como': "Lo están pensando" if espera else "Te respondieron" if t.get('nuevo') else "Te toca mover", 'toca': not espera, 'nota': nota}


QUE_FUE = {'fichaje': "Fichaje", 'prestamo': "Préstamo", 'renovar': "Renovación", 'venta': "Venta", 'cesion': "Cesión"}


def _terminado(estado: dict, t: dict) -> dict:
    j, club = tratos.ubicar(estado, t)
    mi, sale = estado.get('mi_equipo'), t['modo'] in ('venta', 'cesion')
    suyo = club or _club(estado, t['club'])
    t['esta'] = j is not None                            # sigue donde estaba: se puede volver a intentar
    if j is None:
        j = _por_nombre(mi, t['jugador']) or _por_nombre(suyo, t['jugador'])
    m = t['memo']
    cifra = f"{m['meses']} meses" if m.get('meses') and t['modo'] in ('prestamo', 'cesion') else MC.M_dinero(m['salario' if t['modo'] == 'renovar' else 'monto']) \
        if m.get('salario' if t['modo'] == 'renovar' else 'monto') else ''
    bien = t['estado'] == 'cerrado'
    return {'tipo': 'concretada' if bien else 'caida', 'ref': t, 'j': j, 'nombre': t['jugador'], 'de': mi if sale or t['modo'] == 'renovar' else suyo,
            'a': suyo if sale else mi, 'club': t['club'] or ("Tu plantilla" if t['modo'] == 'renovar' else "Agente libre"), 'que': QUE_FUE[t['modo']], 'cifra': cifra,
            'como': "Firmado" if bien else "Se cayó", 'toca': False, 'nota': t['nota']}


def _pase(estado: dict, p: dict, falta: bool) -> dict:
    """Un pase tuyo ya firmado (del historial) o acordado para cuando abra la ventana."""
    mi = estado.get('mi_equipo')
    de, a = (p.get('origen'), p.get('destino')) if falta else (p.get('de'), p.get('a'))
    c_de, c_a = _club(estado, de), _club(estado, a)
    llega = a == getattr(mi, 'nombre', None)
    otro = (de if llega else a) or "Libre"
    from alpha_football.traspasos_pendientes import texto_apertura
    return {'tipo': 'concretada', 'ref': p, 'j': _por_nombre(c_a, p['jugador']) or _por_nombre(c_de, p['jugador']), 'nombre': p['jugador'], 'de': c_de, 'a': c_a,
            'club': "Agente libre" if otro.startswith('Libre') else otro, 'que': "Fichaje" if llega else "Venta" if not otro.startswith('Libre') else "Salida", 'cifra': MC.M_dinero(p['monto']) if p.get('monto') else "Gratis",
            'como': "Acordado" if falta else "Firmado", 'toca': False, 'nota': f"{'Llega' if llega else 'Se va'} {texto_apertura(estado)}." if falta else
            f"{'De' if llega else 'A'} {otro}."}


def _datos(estado: dict) -> dict:
    """{sección: filas}; se rehace dos veces por segundo o cuando cambia algo que se pueda tocar aquí."""
    ofertas, lista = estado.get('ofertas_recibidas') or [], (estado.get('datos_carrera') or {}).get('tratos') or []
    clave = (id(estado.get('mi_equipo')), len(ofertas), [(t['jugador'], t['estado'], t['etapa']) for t in lista])
    cache, ahora = estado.get('_mira_datos'), pygame.time.get_ticks()
    if cache and cache[0] == clave and 0 <= ahora - cache[1] < MC.VIGENCIA_MS:
        return cache[2]
    tratos.repasar(estado)
    dc, temporada = estado.get('datos_carrera') or {}, int(estado.get('temporada', 1) or 1)
    lista = dc.get('tratos') or []
    v = {'recibidas': [_recibida(estado, o) for o in ofertas if o.get('jugador') and o.get('comprador')],
         'enviadas': [_enviada(estado, t) for t in tratos.vivos(estado)],
         'concretadas': [_pase(estado, p, True) for p in reversed(dc.get('traspasos_pendientes') or [])]
         + [_terminado(estado, t) for t in reversed(lista) if t['estado'] == 'cerrado']
         + [_pase(estado, p, False) for p in N.historial(estado, True) if p.get('temporada') == temporada],
         'caidas': [_terminado(estado, t) for t in reversed(lista) if t['estado'] == 'caido']}
    v['recibidas'].sort(key=lambda x: not x['toca'])
    v['todo'] = sorted(v['recibidas'] + v['enviadas'], key=lambda x: not x['toca']) + v['concretadas'] + v['caidas']
    lista = dc.get('tratos') or []
    clave = (clave[0], len(ofertas), [(t['jugador'], t['estado'], t['etapa']) for t in lista])
    estado['_mira_datos'] = (clave, ahora, v)
    return v


# ════════════════════════════════════════════════════════════ lo que se puede hacer con el elegido
def acciones(x: Optional[dict]) -> list:
    """[(clave, texto, tecla)]; la primera es la de Enter."""
    if x is None:
        return []
    ficha = [('ficha', "FICHA (V)", pygame.K_v)] if x['j'] is not None else []
    if x['tipo'] == 'recibida':
        return [('ver', "VER LA OFERTA" if x['toca'] else "VER CÓMO VA", None)] + (
            [('aceptar', "ACEPTAR (A)", pygame.K_a), ('contra', "PEDIR MÁS (C)", pygame.K_c), ('rechazar', "RECHAZAR (R)", pygame.K_r)] if x['toca'] else ficha)
    if x['tipo'] == 'enviada':
        return [('seguir', "CONTINUAR" if x['toca'] else "MEJORAR LA PROPUESTA", None)] + ficha + [('retirar', "RETIRARME (R)", pygame.K_r)]
    if x['tipo'] == 'caida' and x['ref']['modo'] in ('fichaje', 'prestamo', 'renovar') and x['ref'].get('esta'):
        return [('seguir', "VOLVER A INTENTARLO", None)] + ficha
    return ficha


def rects_acciones(n: int) -> list:
    """El principal a lo ancho y los demás en parejas, pegados al borde de abajo."""
    if n <= 0:
        return []
    filas, x, w = 1 + (n - 1 + 1) // 2, R_FICHA.x + 16, R_FICHA.width - 32
    y = R_FICHA.bottom - 14 - filas * 52 + 6
    r = [pygame.Rect(x, y, w, 46)]
    for i in range(n - 1):
        solo = i == n - 2 and i % 2 == 0
        r.append(pygame.Rect(x + (i % 2) * (w // 2 + 4), y + 52 + i // 2 * 52, w if solo else w // 2 - 4, 46))
    return r


def _hacer(estado: dict, x: dict, clave: str) -> Optional[str]:
    ref = x['ref']
    estado.pop('_mira_datos', None)
    if clave == 'ficha':
        MC.abrir_ficha(estado, x['j'], x['a'] if x['tipo'] == 'concretada' else x['de'], x['nota'])
        return None
    if clave in ('ver', 'contra'):
        estado['oferta_sel'] = next(i for i, o in enumerate(estado['ofertas_recibidas']) if o is ref)
        estado['oferta_msg'] = None
        if clave == 'contra':
            OF._abrir_contra(estado, ref)
        return 'ofertas_screen'
    if clave in ('aceptar', 'rechazar'):
        (OF._aceptar_sel if clave == 'aceptar' else OF._rechazar_sel)(estado, ref)
        _avisar(estado, *(estado.pop('oferta_msg', None) or ("Listo.", 'verde')))
    elif clave == 'retirar':
        tratos.retirarse(estado, ref)
        _avisar(estado, f"Te levantaste de la mesa: {x['nombre']}")
    elif clave == 'seguir':
        j, club = tratos.ubicar(estado, ref)
        if j is None:
            _avisar(estado, f"{x['nombre']} ya no está disponible", 'rojo')
            return None
        if ref['modo'] == 'fichaje':
            from alpha_football.market import puede_fichar
            ok, motivo = puede_fichar(estado['mi_equipo'], j, 0)
            if not ok:
                _avisar(estado, motivo, 'rojo')
                return None
        return N.iniciar_negociacion(estado, j, club, ref['modo'], 'mira_screen')
    return None


def _avisar(estado: dict, texto: str, color: str = 'verde') -> None:
    estado['mira_msg'] = (texto, pygame.time.get_ticks() + 3500, color)


# ════════════════════════════════════════════════════════════ el dibujo
def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x, R_LISTA.y + i * 89, R_LISTA.width - 12, 83)


def _sello(screen, r_der: int, y: int, x: dict) -> pygame.Rect:
    """Cómo va, en una etiqueta: rojo si te toca, tinta si esperas, papel con borde si ya terminó."""
    w = M.fuente(17, 'negrita').size(x['como'])[0] + 22
    r = pygame.Rect(r_der - w, y, w, 28)
    fondo = M.ROJO if x['toca'] else M.TINTA if x['tipo'] in ('recibida', 'enviada') else M.PAPEL
    pygame.draw.rect(screen, fondo, r)
    pygame.draw.rect(screen, M.TINTA, r, 2)
    M.texto(screen, x['como'], r.center, 17, 'negrita', M.TINTA if fondo == M.PAPEL else M.PAPEL, 'center')
    return r


def _dibujar_fila(screen, r: pygame.Rect, estado: dict, x: dict, elegida: bool, encima: bool) -> None:
    MC.fila_de_lista(screen, r, elegida, encima)
    MC.cara(screen, (r.x, r.y, 78, r.height), estado, x['j'], x['de'], 1.3)
    _sello(screen, r.right - 14, r.y + 10, x)
    M.insignia(screen, x['a'] if x['tipo'] == 'recibida' or x['de'] is estado.get('mi_equipo') and x['a'] is not x['de'] else x['de'], (r.x + 112, r.centery), 46)
    tx = r.x + 148
    M.texto(screen, x['nombre'], (tx, r.y + 24), 26, 'titulo', ancla='midleft', ancho=r.right - tx - 214, minimo=17)
    d = M.texto(screen, x['cifra'], (r.right - 16, r.y + 60), 28, 'titulo', ancla='midright', ancho=180, minimo=17)
    M.texto(screen, f"{x['que']} · {x['club']}", (tx, r.y + 48), 17, 'negrita', ancla='midleft', ancho=d.x - tx - 12, minimo=14)
    M.texto(screen, x['nota'], (tx, r.y + 68), 16, 'texto', ancla='midleft', ancho=d.x - tx - 12, minimo=14)


def _dibujar_ficha(screen, estado: dict, x: dict, mouse_pos) -> None:
    """El elegido: su foto, de dónde a dónde, la cifra, lo último que se dijo y los botones."""
    mundo.hoja(screen, MC.SECCION, R_FICHA, mundo.MANILA)
    MC.cara(screen, R_FOTO, estado, x['j'], x['de'], 1.1)
    navegacion.registrar(R_FOTO, "VER FICHA")
    tx, w = R_FOTO.right + 16, R_FICHA.right - R_FOTO.right - 30
    ls, px = M.lineas_que_caben(x['nombre'], w, 32, 'titulo', 2, 20)
    for i, t in enumerate(ls):
        M.texto(screen, t, (tx, R_FICHA.y + 26 + i * 32), px, 'titulo', ancla='midleft')
    j = x['j']
    if j is not None:
        from alpha_football.posiciones import puesto_de
        M.texto(screen, f"{puesto_de(j)}, {j.edad} años, media {j.overall}", (tx, R_FICHA.y + 88), 17, 'negrita', ancla='midleft', ancho=w, minimo=14)
    y = R_FICHA.y + 146
    if x['de'] is x['a']:
        M.insignia(screen, x['a'], (tx + 34, y), 64)
    else:
        for c, cx in ((x['de'], tx + 34), (x['a'], tx + 168)):
            if c is not None:
                M.insignia(screen, c, (cx, y), 64)
            else:
                M.texto(screen, "Libre", (cx, y), 20, 'negrita', ancla='center')
        pygame.draw.line(screen, M.TINTA, (tx + 76, y), (tx + 118, y), 6)
        M.poligono(screen, [(tx + 112, y - 12), (tx + 128, y), (tx + 112, y + 12)], M.TINTA)
    y = R_FOTO.bottom + 28
    d = M.texto(screen, x['que'], (R_FICHA.x + 16, y), 20, 'negrita', ancla='midleft', ancho=230, minimo=15)
    if x['cifra']:
        M.texto(screen, x['cifra'], (R_FICHA.right - 16, y), 38, 'titulo', ancla='midright', ancho=R_FICHA.right - d.right - 34, minimo=20)
    y += 26
    hechos = rects_acciones(len(acciones(x)))
    tope = hechos[0].y - 10 if hechos else R_FICHA.bottom - 14
    frases = [(False, x['nota'])] if x['nota'] else []
    if x['tipo'] == 'enviada':
        frases = [(q == 'tu', t) for q, t, _m in x['ref']['charla'][-2:]] or frases
        if not x['toca']:
            frases.append((False, x['nota']))
    elif x['tipo'] == 'recibida' and not x['ref'].get('prestamo'):
        frases.insert(0, (False, f"{OF._frente_al_valor(int(x['ref'].get('monto', 0) or 0), OF._valor_de(j))}. {OF.hueco_en_once(estado, j)}"))
    for mia, t in frases:
        ls, px = M.lineas_que_caben(t, R_FICHA.width - 76, 17, 'negrita', 3, 14)
        alto = 12 + len(ls) * 20
        if y + alto > tope:
            break
        r = pygame.Rect(R_FICHA.x + (44 if mia else 16), y, R_FICHA.width - 60, alto)
        pygame.draw.rect(screen, M.TINTA if mia else M.PAPEL, r)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (r.x + 10, r.y + 16 + i * 20), px, 'negrita', M.PAPEL if mia else M.TINTA, 'midleft')
        y += alto + 6
    for i, ((_c, t, _k), r) in enumerate(zip(acciones(x), hechos)):
        M.boton(screen, r, t, r.collidepoint(mouse_pos), principal=i == 0, px=19)


def _dibujar_vacio(screen, sec: str, mouse_pos) -> None:
    titulo, frase = VACIOS[sec]
    M.texto(screen, titulo, (48, 300), 54, 'titulo', M.PAPEL, 'midleft', 1180)
    M.texto(screen, frase, (48, 356), 21, 'negrita', MC.AZUL_CLARO, 'midleft', 1180)
    M.boton(screen, R_BUSCAR, "PONER EN VENTA" if sec == 'recibidas' else "BUSCAR JUGADORES", R_BUSCAR.collidepoint(mouse_pos), principal=True)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        if estado.get('mi_equipo') is None:
            return 'league_screen'
        if estado.get('mira_sec') not in VACIOS:         # la primera vez: la lista si hay algo; si no, tus favoritos
            estado['mira_sec'] = 'todo'
            if not _datos(estado)['todo']:
                return 'favoritos_screen'
        mouse_pos, eventos = pygame.mouse.get_pos(), list(pygame.event.get())
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        destino, eventos = MC.atender(estado, 'mira_screen', eventos)
        if destino:
            return destino
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            filas = _datos(estado)[estado['mira_sec']]
            sel = max(0, min(int(estado.get('mira_sel', 0) or 0), len(filas) - 1))
            x = filas[sel] if filas else None
            pide = seccion_pedida(ev)
            if pide:
                destino = ir_a(estado, pide, 'mira_screen')
                if destino:
                    return destino
                continue
            hago = None
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if R_VOLVER.collidepoint(ev.pos):
                    return 'league_screen'
                if x is None:
                    if R_BUSCAR.collidepoint(ev.pos):
                        if estado['mira_sec'] == 'recibidas':
                            estado['plantilla_tab'] = 'jugadores'
                            return 'plantilla_screen'
                        return 'buscador_screen'
                    continue
                hechos = acciones(x)
                hago = next((c for (c, _t, _k), r in zip(hechos, rects_acciones(len(hechos))) if r.collidepoint(ev.pos)), None)
                if hago is None and R_FOTO.collidepoint(ev.pos) and x['j'] is not None:
                    hago = 'ficha'
                ini = int(estado.get('mira_ini', 0) or 0)
                for i in range(min(FILAS_VISIBLES, len(filas) - ini)):
                    if rect_fila(i).collidepoint(ev.pos):
                        if ini + i == sel and x['j'] is not None and not getattr(ev, 'nav', False):      # otro clic en el elegido: su ficha
                            hago = 'ficha'
                        estado['mira_sel'] = ini + i
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    claves = [c for c, _t, _w in SECCIONES if c != 'favoritos']
                    ir_a(estado, claves[(claves.index(estado['mira_sec']) + (1 if ev.key == pygame.K_RIGHT else -1)) % len(claves)], 'mira_screen')
                elif x is None:
                    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        return 'buscador_screen'
                elif ev.key in (pygame.K_UP, pygame.K_DOWN):
                    estado['mira_sel'] = max(0, min(len(filas) - 1, sel + (1 if ev.key == pygame.K_DOWN else -1)))
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    hago = next((c for c, _t, _k in acciones(x)), None)
                elif ev.key == pygame.K_v:
                    hago = 'ficha' if x['j'] is not None else None
                else:
                    hago = next((c for c, _t, k in acciones(x) if k == ev.key), None)
            if hago:
                destino = _hacer(estado, x, hago)
                if destino:
                    return destino

        # --- Dibujo ---
        sec = estado['mira_sec']
        filas = _datos(estado)[sec]
        sel = estado['mira_sel'] = max(0, min(int(estado.get('mira_sel', 0) or 0), len(filas) - 1))
        MC.cabecera(screen, estado, 'mira_screen', mouse_pos, R_VOLVER)
        dibujar_secciones(screen, estado, sec, mouse_pos)
        if not filas:
            _dibujar_vacio(screen, sec, mouse_pos)
        else:
            ini = rueda.seguir(estado, 'mira_ini', sel, FILAS_VISIBLES, len(filas))
            for i, x in enumerate(filas[ini:ini + FILAS_VISIBLES]):
                r = rect_fila(i)
                navegacion.fila(r, 'mira', ini + i, sel, len(filas), enter=True)
                _dibujar_fila(screen, r, estado, x, ini + i == sel, r.collidepoint(mouse_pos))
            M.deslizador(screen, (R_LISTA.right - 6, R_LISTA.y, 6, R_LISTA.height), ini, FILAS_VISIBLES, len(filas), R_LISTA,
                         lambda n: estado.__setitem__('mira_ini', n))
            _dibujar_ficha(screen, estado, filas[sel], mouse_pos)
        msg = estado.get('mira_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (M.ANCHO // 2, 676), msg[2] == 'rojo')
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en mira_screen: {e}", exc_info=True)
        return 'league_screen'
