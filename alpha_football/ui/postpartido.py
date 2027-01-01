# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — PANTALLA POST-PARTIDO (v4.1.0)
Antes de CONTINUAR (partido en vivo o simulado): el resultado con sus goles, la figura del partido y tres pestañas:
notas de los dos equipos, tabla (liga o copa) y los demás resultados; abajo, lo que te deja el partido. La usan
match_screen y prepartido_screen: arman los datos con `armar_datos` y dibujan con `render`.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import posesion
from alpha_football import reloj_partido as RJ
from alpha_football.partido_ctx import clave, minutos_jugados, nota_en_vivo
from alpha_football.ui import manga as M
from alpha_football.ui import navegacion

logger = logging.getLogger(__name__)

R_MARCADOR = pygame.Rect(20, 12, 1240, 132)
R_TAB_CALIF = pygame.Rect(20, 154, 200, 36)
R_TAB_TABLA = pygame.Rect(226, 154, 200, 36)
R_TAB_RES = pygame.Rect(432, 154, 200, 36)
R_TAB_CAMINO = pygame.Rect(638, 154, 200, 36)          # en los amistosos ocupa el sitio de la tabla
PESTANAS = ('calificaciones', 'tabla', 'resultados', 'camino')
R_PANEL = pygame.Rect(20, 198, 1240, 440)
R_FIGURA = pygame.Rect(R_PANEL.x, R_PANEL.y, 290, R_PANEL.height)
R_CONTINUAR = pygame.Rect(980, 646, 280, 46)
R_CONSECUENCIAS = pygame.Rect(20, 646, 948, 46)

TIPOS_LINEA = ('gol', 'amarilla', 'roja', 'lesion', 'cambio', 'penal_fallado')
_ORDEN_POS = {'POR': 0, 'DEF': 1, 'MED': 2, 'DEL': 3}
FILAS_VISIBLES = 16
FILA_H = 25
AMARILLO = (255, 214, 0)          # la tarjeta: el único color que no es de la tinta


def _nombre(j) -> str:
    return getattr(j, 'nombre_completo', None) or getattr(j, 'apellido', None) or '?'


def fmt_minuto(minuto) -> str:
    """El minuto como se lee en la tele: la adición (solo al final) va como 90+X' o 120+X'."""
    try:
        m = int(minuto or 0)
    except (TypeError, ValueError):
        return f"{minuto}'"
    return f"{RJ.texto(m)}'"


# ------------------------------------------------------------------ datos
def linea_de_tiempo(eventos: list, local, visitante) -> list:
    """Goles, tarjetas, lesiones, cambios y penales fallados en orden: {'minuto','tipo','lado','texto'}."""
    out = []
    for ev in eventos or []:
        try:
            t = ev.get('tipo')
            if t not in TIPOS_LINEA:
                continue
            lado = ev.get('lado') or ('l' if ev.get('equipo_id') == getattr(local, 'id', None) else 'v')
            j = ev.get('jugador')
            nom = _nombre(j) if j is not None else (ev.get('detalle') or '')
            if t == 'gol':
                texto = nom + (" (penal)" if ev.get('penal') else
                               f" (asist. {getattr(ev['asistente'], 'apellido', '')})" if ev.get('asistente') else "")
            elif t == 'roja':
                texto = nom + (" (2ª amarilla)" if ev.get('motivo') == 'doble amarilla' else " (roja directa)")
            elif t == 'lesion':
                texto = f"{nom} (lesión)"
            elif t == 'cambio':
                sale = ev.get('sale_obj') or ev.get('sale')
                texto = f"Entra {getattr(j, 'apellido', nom)}, sale {getattr(sale, 'apellido', None) or _nombre(sale)}"
            elif t == 'penal_fallado':
                texto = f"{nom} falla un penal"
            else:
                texto = nom
            out.append({'minuto': int(ev.get('minuto', 0) or 0), 'tipo': t, 'lado': lado, 'texto': texto})
        except Exception as e:
            logger.error(f"linea_de_tiempo: evento inválido {ev.get('tipo')}: {e}")
    out.sort(key=lambda x: x['minuto'])
    return out


def por_carril(eventos: list, local) -> dict:
    """Las llegadas de cada equipo por carril: {'l': {-1: [llegadas, tiros, goles], 0: …, 1: …, 'robos': n}, 'v': …}."""
    out = {lado: {-1: [0, 0, 0], 0: [0, 0, 0], 1: [0, 0, 0], 'robos': 0, 'parado': 0} for lado in 'lv'}
    for ev in eventos or []:
        lado = ev.get('lado') or ('l' if ev.get('equipo_id') == getattr(local, 'id', None) else 'v')
        if ev.get('carril') not in (-1, 0, 1):
            out[lado]['parado'] += ev.get('tipo') == 'gol'
            continue
        if ev.get('tipo') in ('atajada', 'defensa'):           # ahí el evento es del que defiende
            lado = 'v' if lado == 'l' else 'l'
        c = out[lado][ev['carril']]
        c[0] += 1
        c[1] += ev.get('tipo') != 'defensa'
        c[2] += ev.get('tipo') == 'gol'
        out[lado]['robos'] += bool(ev.get('robo'))
    return out


def lectura_carriles(c: dict) -> str:
    """Una línea sobre cómo atacó ese equipo."""
    total = sum(c[k][0] for k in (-1, 0, 1))
    if not total:
        return "No llegó ni una vez. Ni de visita."
    k = max((-1, 0, 1), key=lambda x: (c[x][0], c[x][2]))
    goles = [x for x in (-1, 0, 1) if c[x][2]]
    donde = {-1: "la izquierda", 0: "el centro", 1: "la derecha"}
    if c[k][0] / total < .45:
        t = "Repartió el ataque por toda la cancha."
    else:
        t = f"Cargó por {donde[k]}: {round(c[k][0] * 100 / total)} % de sus llegadas."
    if len(goles) == 1 and not c['parado']:
        t += f" Todo el daño, por {donde[goles[0]]}."
    elif not goles and not c['parado'] and total >= 8:
        t += " Llegó mucho y no metió nada."
    return t


def _goles(eventos: list, local, lado: str) -> str:
    """«Haaland 12', 40' · De Bruyne 63'» del equipo de ese lado."""
    r: dict = {}
    for ev in sorted((e for e in eventos or [] if e.get('tipo') == 'gol'), key=lambda e: e.get('minuto', 0)):
        if (ev.get('lado') or ('l' if ev.get('equipo_id') == getattr(local, 'id', None) else 'v')) == lado:
            j = ev.get('jugador')
            r.setdefault(getattr(j, 'apellido', None) or _nombre(j), []).append(fmt_minuto(ev.get('minuto')) + (" (p)" if ev.get('penal') else ""))
    return " · ".join(f"{n} {', '.join(ms)}" for n, ms in r.items())


def consecuencias(estado: dict, datos: dict) -> list:
    """Lo que te deja el partido, en frases cortas: el puesto en la tabla y las bajas de tu equipo."""
    if estado.get('torneo_libre') or estado.get('reto_partido'):
        return [(estado.get('torneo_libre') or estado['reto_partido'])['nota']]
    if datos.get('modo') == 'amistoso':
        return ["Era amistoso: ni puntos, ni bajas, ni excusas."]
    out, mi = [], estado.get('mi_equipo')
    try:
        antes = datos.get('pos_antes')
        if antes and mi is not None and datos.get('modo') == 'liga':
            ahora = posicion_liga(estado.get('liga'), mi.id)
            out.append(f"Subes del {antes}.º al {ahora}.º" if ahora < antes else f"Bajas del {antes}.º al {ahora}.º" if ahora > antes
                       else f"Sigues {ahora}.º")
        elif datos.get('modo') == 'copa':
            out.append(_linea_copa(estado, datos))
        equipos = datos.get('equipos') or (None, None)
        lado = 'filas_l' if getattr(equipos[0], 'id', None) == getattr(mi, 'id', -1) else 'filas_v'
        for clave_, frase in (('lesion', "Lesión: "), ('roja', "Suspendidos: ")):
            nombres = [f['nombre'] for f in datos.get(lado, []) if f[clave_]]
            if nombres:
                out.append(frase + ", ".join(nombres))
    except Exception as e:
        logger.error(f"No se pudieron leer las consecuencias del partido: {e}")
    return [x for x in out if x]


def filas_calificaciones(ctx, notas: dict, lado: str) -> list:
    """Titulares (por puesto) y luego los que entraron, con nota, goles, asistencias y tarjetas."""
    if ctx is None:
        return []
    mins = minutos_jugados(ctx)
    inc = {i['jugador_id']: i['tipo'] for i in ctx.incidencias}
    filas = []
    for k, ld in ctx.lado_jugador.items():
        if ld != lado or (mins.get(k, 0) <= 0 and k not in ctx.fuera):
            continue
        j = ctx.jugadores.get(k)
        entro = int(ctx.entrada.get(k, 0))
        filas.append({
            'clave': k, 'nombre': _nombre(j), 'pos': ctx.posicion.get(k, getattr(j, 'posicion', 'MED')),
            'nota': float(notas.get(k, nota_en_vivo(ctx, k))), 'g': ctx.goles.get(k, 0), 'a': ctx.asist.get(k, 0),
            'atj': ctx.atajadas.get(k, 0), 'amar': ctx.amarillas.get(k, 0), 'roja': inc.get(k) == 'sancion', 'lesion': inc.get(k) == 'lesion',
            'entro': entro if entro > 0 else None,
            'salio': ctx.salida.get(k) if k in ctx.salida and k not in ctx.fuera else None,
        })
    filas.sort(key=lambda f: (f['entro'] is not None, f['entro'] or 0, _ORDEN_POS.get(f['pos'], 9)))
    return filas


def posicion_liga(liga, equipo_id) -> int:
    """Posición (1 = primero) por puntos, diferencia y goles a favor; 0 si no está."""
    try:
        orden = sorted(getattr(liga, 'equipos', []) or [],
                       key=lambda e: (getattr(e, 'puntos', 0), getattr(e, 'gf', 0) - getattr(e, 'gc', 0),
                                      getattr(e, 'gf', 0)), reverse=True)
        return next((i + 1 for i, e in enumerate(orden) if e.id == equipo_id), 0)
    except Exception as e:
        logger.error(f"posicion_liga: {e}")
        return 0


def armar_datos(estado: dict, modo: str, local, visitante, gl: int, gv: int, ctx, notas: dict,
                eventos: list, penales: Optional[str] = None, pos_antes: Optional[int] = None) -> dict:
    """Guarda en estado['postpartido'] lo que muestra la pantalla y deja la pestaña en CALIFICACIONES."""
    try:
        filas_l = filas_calificaciones(ctx, notas or {}, 'l')
        filas_v = filas_calificaciones(ctx, notas or {}, 'v')
        todas = filas_l + filas_v
        fig = max(todas, key=lambda f: f['nota']) if todas else None
        datos = {
            'modo': modo or 'liga',
            'titulo': (f"{getattr(local, 'corto', None) or local.nombre} {gl} - {gv} "
                       f"{getattr(visitante, 'corto', None) or visitante.nombre}"
                       + (f"  ({penales} PEN)" if penales else "  (prórroga)" if ctx is not None and ctx.prorroga else "")),
            'local': getattr(local, 'nombre', ''), 'visitante': getattr(visitante, 'nombre', ''),
            'filas_l': filas_l, 'filas_v': filas_v,
            'figura': (fig['nombre'], fig['nota']) if fig else None,
            'equipos': (local, visitante), 'marcador': (gl, gv), 'penales': penales,
            'figura_fila': dict(fig, lado='l' if any(f is fig for f in filas_l) else 'v', jugador=ctx.jugadores.get(fig['clave'])) if fig else None,
            'goles': tuple(_goles(eventos, local, lado) for lado in 'lv'),
            'linea': linea_de_tiempo(eventos, local, visitante),
            'carriles': por_carril(eventos, local), 'posesion': posesion.hasta(ctx),
            'pos_antes': pos_antes,
            'resultados_ref': _ref_resultados(estado, modo, local, visitante),
        }
    except Exception as e:
        logger.error(f"armar_datos del post-partido: {e}")
        datos = {'modo': modo or 'liga', 'titulo': f"{gl} - {gv}", 'filas_l': [], 'filas_v': [],
                 'figura': None, 'linea': [], 'pos_antes': pos_antes, 'local': '', 'visitante': ''}
    estado['postpartido'] = datos
    estado['postpartido_tab'] = 'calificaciones'
    estado['postpartido_scroll'] = 0
    try:   # antes que la prensa: la rueda puede preguntar por los lujos
        if (modo or 'liga') != 'amistoso':
            from alpha_football import fantasia
            fantasia.tras_partido(estado, ctx, eventos, local, visitante, gl, gv)
    except Exception as e:
        logger.error(f"lujos del post-partido: {e}")
    try:   # v0.4.23.0: la tensión de la prensa se gasta con el partido oficial y se ofrece la conferencia posterior
        if (modo or 'liga') != 'amistoso':
            from alpha_football import prensa
            prensa.consumir_tension(estado, None if (modo or 'liga') == 'liga' else (local, visitante))
            if prensa.vigente(estado):                      # la promesa de la previa se cumple o se rompe
                from alpha_football import prensa_efectos
                prensa.resolver_promesa(estado, *prensa_efectos.datos_del_partido(
                    estado, local, visitante, gl, gv, modo or 'liga', penales))
            prensa.evaluar_post(estado, local, visitante, gl, gv, modo or 'liga', pos_antes=pos_antes)
    except Exception as e:
        logger.error(f"prensa del post-partido: {e}")
    try:   # v0.4.23.0: logros del DT (partidos dirigidos, racha, clásicos, salvado en la última jornada)
        if (modo or 'liga') in ('liga', 'copa'):
            from alpha_football import logros
            logros.registrar_partido(estado, local, visitante, gl, gv, modo or 'liga', pos_antes=pos_antes,
                                     eventos=eventos, ctx=ctx, penales=penales)
    except Exception as e:
        logger.error(f"logros del post-partido: {e}")
    return datos


def _ref_resultados(estado: dict, modo: str, local, visitante) -> Optional[dict]:
    """Qué fecha mostrar en RESULTADOS: la jornada de liga del partido o la fecha de copa.
    Se guarda la referencia (no los marcadores) porque en copa el resto de la fecha puede
    jugarse después de armar el post-partido."""
    try:
        if modo == 'copa':
            p = estado.get('partido_copa_dict') or {}
            from alpha_football import competiciones as K
            t = p.get('tipo') or K.tipo_copa_user(estado)
            if t == 'nacional':
                return {'tipo': 'nacional', 'fecha': int(p['fecha'])}
            return {'tipo': 'copa', 'copa': t, 'fecha': int(p['fecha'])} if t and p.get('fecha') is not None else None
        if modo == 'liga':
            liga = estado.get('liga')
            ids = {getattr(local, 'id', None), getattr(visitante, 'id', None)}
            p = next((x for x in reversed(getattr(liga, 'calendario', []) or [])
                      if {x.local_id, x.visitante_id} == ids and x.jugado), None)
            return {'tipo': 'liga', 'jornada': int(p.jornada)} if p is not None else None
    except Exception as e:
        logger.error(f"No se pudo ubicar la fecha del partido para RESULTADOS: {e}")
    return None


def resultados_fecha(estado: dict, ref: Optional[dict]) -> list:
    """[(local, goles_l, goles_v, visitante, jugado, es_del_user)] de la jornada/fecha del partido."""
    if not ref:
        return []
    user = getattr(estado.get('mi_equipo'), 'nombre', '')
    try:
        if ref.get('tipo') == 'liga':
            liga = estado.get('liga')
            nombres = {e.id: e.nombre for e in getattr(liga, 'equipos', []) or []}
            return [(nombres.get(p.local_id, '?'), p.goles_local, p.goles_visitante, nombres.get(p.visitante_id, '?'),
                     bool(p.jugado), user in (nombres.get(p.local_id), nombres.get(p.visitante_id)))
                    for p in getattr(liga, 'calendario', []) or [] if p.jornada == ref['jornada']]
        if ref.get('tipo') == 'nacional':
            from alpha_football import copas_nacionales as NAC
            rondas = (NAC.copa_user(estado) or {}).get('rondas') or []
            partidos = rondas[ref['fecha']]['partidos'] if ref['fecha'] < len(rondas) else []
            return [(p['local'], p['gl'], p['gv'], p['visitante'], p['jugado'], user in (p['local'], p['visitante']))
                    for p in partidos]
        from alpha_football import competiciones as K
        c = K.copa(estado, ref.get('copa')) or {}
        return [(p['local'], p.get('gl', 0), p.get('gv', 0), p['visitante'], bool(p.get('jugado')),
                 user in (p['local'], p['visitante']))
                for p in c.get('partidos', []) if p.get('fecha') == ref.get('fecha')]
    except Exception as e:
        logger.error(f"No se pudieron leer los resultados de la fecha: {e}")
        return []


# ------------------------------------------------------------------ dibujo
def dibujar_icono(screen, tipo: str, centro: tuple) -> None:
    """Íconos dibujados (la fuente no tiene emojis): gol, amarilla, roja, lesión, cambio, penal fallado."""
    try:
        x, y = int(centro[0]), int(centro[1])
        if tipo == 'gol':
            pygame.draw.circle(screen, M.PAPEL, (x, y), 8)
            pygame.draw.circle(screen, M.TINTA, (x, y), 8, 2)
            pygame.draw.circle(screen, M.TINTA, (x, y), 3)
        elif tipo in ('amarilla', 'roja'):
            r = pygame.Rect(x - 5, y - 7, 11, 15)
            pygame.draw.rect(screen, AMARILLO if tipo == 'amarilla' else M.ROJO, r)
            pygame.draw.rect(screen, M.TINTA, r, 2)
        elif tipo == 'lesion':
            pygame.draw.circle(screen, M.TINTA, (x, y), 9)
            pygame.draw.circle(screen, M.PAPEL, (x, y), 8)
            pygame.draw.rect(screen, M.ROJO, pygame.Rect(x - 5, y - 1, 10, 3))
            pygame.draw.rect(screen, M.ROJO, pygame.Rect(x - 1, y - 5, 3, 10))
        elif tipo == 'cambio':
            M.poligono(screen, [(x - 8, y), (x - 3, y - 7), (x + 2, y)], M.TINTA)
            M.poligono(screen, [(x - 2, y + 1), (x + 3, y + 8), (x + 8, y + 1)], M.ROJO)
        elif tipo == 'penal_fallado':
            pygame.draw.line(screen, M.ROJO, (x - 6, y - 6), (x + 6, y + 6), 3)
            pygame.draw.line(screen, M.ROJO, (x - 6, y + 6), (x + 6, y - 6), 3)
    except Exception as e:
        logger.error(f"No se pudo dibujar el ícono {tipo}: {e}")


def _persona(datos: dict, estado: dict):
    """El muñeco de la figura del partido (se viste una sola vez)."""
    if '_persona' not in datos:
        from alpha_football.ui import vinetas as V
        f = datos['figura_fila']
        datos['_persona'] = V.Reparto(*datos['equipos'], estado).de(f['jugador'], f['lado'])
    return datos['_persona']


def _dibujar_figura(screen, estado: dict, datos: dict) -> None:
    from alpha_football.ui import vinetas as V
    r, f = R_FIGURA, datos.get('figura_fila')
    M.vineta(screen, r, M.TONO)
    if not f or f.get('jugador') is None:
        M.texto(screen, "Nadie se lució.", r.center, 20, 'negrita', ancla='center')
        return
    M.velocidad(screen, r.inflate(-6, -6), (142, 190), 9, 26, M.PAPEL, .45)
    img = V.figura(_persona(datos, estado), 'puño', 352)
    antes = screen.get_clip()
    screen.set_clip(r.inflate(-6, -6))
    screen.blit(img, img.get_rect(midtop=(r.centerx - 6, r.y + 52)))
    screen.set_clip(antes)
    M.tira(screen, (r.x - 6, r.y + 12, 222, 34), M.TINTA, 10)
    M.texto(screen, "Figura del partido", (r.x + 14, r.y + 29), 19, 'negrita', M.PAPEL, 'midleft', 190)
    pie = pygame.Rect(r.x, r.bottom - 84, r.width, 84)
    pygame.draw.rect(screen, M.TINTA, pie)
    M.texto(screen, f"{f['nota']:.1f}", (pie.right - 14, pie.centery + 4), 62, 'titulo', M.PAPEL, 'midright')
    ls, px = M.lineas_que_caben(f['nombre'], 176, 24, 'negrita', 2, 16)
    logros = " · ".join(t for t in (f"{f['g']} gol{'es' if f['g'] > 1 else ''}" if f['g'] else "", f"{f['a']} asist." if f['a'] else "",
                                    f"{f['atj']} atajada{'s' if f['atj'] > 1 else ''}" if f.get('atj') else "") if t)
    y = pie.centery - (len(ls) * round(px * 1.12) + (18 if logros else 0)) // 2
    for ln in ls:
        M.texto(screen, ln, (pie.x + 14, y), px, 'negrita', M.PAPEL)
        y += round(px * 1.12)
    if logros:
        M.texto(screen, logros, (pie.x + 14, y), 16, 'texto', M.GRIS_CLARO, ancho=176, minimo=14)


def _dibujar_calificaciones(screen, estado: dict, datos: dict, scroll: int) -> None:
    from alpha_football.ui import vinetas as V
    _dibujar_figura(screen, estado, datos)
    x_ini = R_FIGURA.right + 14
    ancho = (R_PANEL.right - x_ini - 18) // 2
    fig = (datos.get('figura_fila') or {}).get('clave')
    for i, (titulo, filas) in enumerate(((datos.get('local', ''), datos.get('filas_l', [])),
                                         (datos.get('visitante', ''), datos.get('filas_v', [])))):
        x0, y = x_ini + i * (ancho + 18), R_PANEL.y
        pygame.draw.rect(screen, M.TINTA, (x0, y, ancho, 32))
        if datos.get('equipos'):
            screen.blit(V.insignia(datos['equipos'][i], 24), (x0 + 8, y + 4))
        pelota = datos.get('posesion')
        if pelota:
            M.texto(screen, f"{pelota[i]} % de posesión", (x0 + ancho - 62, y + 16), 16, 'negrita', M.PAPEL, 'midright')
        M.texto(screen, titulo, (x0 + 38, y + 16), 18, 'negrita', M.PAPEL, 'midleft', ancho - (240 if pelota else 100), 14)
        M.texto(screen, "Nota", (x0 + ancho - 10, y + 16), 16, 'texto', M.GRIS_CLARO, 'midright')
        y += 34
        for f in filas[scroll:scroll + FILAS_VISIBLES]:
            cy = y + FILA_H // 2
            if f['clave'] == fig:
                pygame.draw.rect(screen, M.TONO, (x0, y, ancho, FILA_H - 1))
            M.texto(screen, f['pos'], (x0 + 6, cy), 14, 'negrita', M.GRIS, 'midleft')
            nombre = f['nombre'] + (f" ({fmt_minuto(f['entro'])})" if f['entro'] else "")
            iconos = (['gol'] * min(3, f['g']) + (['amarilla'] if f['amar'] and not f['roja'] else []) + (['roja'] if f['roja'] else [])
                      + (['lesion'] if f['lesion'] else []) + (['cambio'] if f['salio'] else []))
            extra = " ".join(t for t in (f"{f['atj']} atj." if f.get('atj') else "", f"{f['a']} as." if f['a'] else "") if t)
            ix = x0 + ancho - 62
            for t in reversed(iconos):
                dibujar_icono(screen, t, (ix, cy))
                ix -= 20
            if extra:
                ix = M.texto(screen, extra, (ix + 8, cy), 15, 'negrita', M.GRIS, 'midright').x - 8
            M.texto(screen, nombre, (x0 + 44, cy), 17, 'negrita' if f['clave'] == fig else 'texto', ancla='midleft', ancho=ix - x0 - 44, minimo=14)
            M.texto(screen, f"{f['nota']:.1f}", (x0 + ancho - 10, cy), 19, 'negrita', M.ROJO if f['nota'] < 5.5 else M.TINTA, 'midright')
            pygame.draw.line(screen, M.PISTA, (x0, y + FILA_H - 1), (x0 + ancho, y + FILA_H - 1))
            y += FILA_H
    total = max(len(datos.get('filas_l', [])), len(datos.get('filas_v', [])))
    M.deslizador(screen, (R_PANEL.right - 5, R_PANEL.y + 34, 5, FILAS_VISIBLES * FILA_H), scroll, FILAS_VISIBLES, total,
                 R_PANEL, lambda n: estado.__setitem__('postpartido_scroll', n))


def _vacio(screen, t: str) -> None:
    M.vineta(screen, R_PANEL, con_trama=True)
    M.texto(screen, t, (R_PANEL.x + 24, R_PANEL.y + 36), 22, 'negrita', ancla='midleft')


def _dibujar_tabla_liga(screen, estado: dict, datos: dict) -> None:
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    if liga is None or not getattr(liga, 'equipos', None):
        _vacio(screen, "Todavía no hay tabla.")
        return
    orden = sorted(liga.equipos, key=lambda e: (getattr(e, 'puntos', 0), getattr(e, 'gf', 0) - getattr(e, 'gc', 0),
                                                getattr(e, 'gf', 0)), reverse=True)
    M.vineta(screen, R_PANEL)
    antes, mia, filas = datos.get('pos_antes'), -1, []
    for i, e in enumerate(orden):
        cambio = ""
        if mi is not None and e.id == mi.id:
            mia = i
            if antes:
                cambio = f"▲ antes {antes}.º" if i + 1 < antes else f"▼ antes {antes}.º" if i + 1 > antes else "= igual"
        gf, gc = getattr(e, 'gf', 0), getattr(e, 'gc', 0)
        filas.append([i + 1, '', e.nombre, cambio, getattr(e, 'pj', 0), getattr(e, 'pg', 0), getattr(e, 'pe', 0), getattr(e, 'pp', 0), gf, gc,
                      f"{gf - gc:+d}" if gf != gc else "0", getattr(e, 'puntos', 0)])
    alto = min(30, (R_PANEL.height - 40) // max(1, len(orden)))
    M.tabla(screen, (R_PANEL.x + 16, R_PANEL.y + 6, R_PANEL.width - 32, R_PANEL.height - 12),
            [("#", 44, 'centro'), ("", 36, 'izq'), ("Club", 364, 'izq'), ("", 164, 'izq'), ("PJ", 70, 'centro'), ("G", 70, 'centro'), ("E", 70, 'centro'),
             ("P", 70, 'centro'), ("GF", 80, 'centro'), ("GC", 80, 'centro'), ("Dif.", 80, 'centro'), ("Pts.", 80, 'der')],
            filas, alto, min(18, alto - 4), mia)
    for i, e in enumerate(orden):
        M.insignia(screen, e, (R_PANEL.x + 78, R_PANEL.y + 31 + i * alto + alto // 2), alto - 6)


def _es_nacional(datos: dict) -> bool:
    return (datos.get('resultados_ref') or {}).get('tipo') == 'nacional'


def _linea_copa(estado: dict, datos: dict) -> str:
    """Cómo quedas en la copa del partido que se acaba de jugar: la nacional o la internacional."""
    if _es_nacional(datos):
        from alpha_football import copas_nacionales as NAC
        return f"{NAC.nombre((NAC.copa_user(estado) or {}).get('pais') or NAC.pais_user(estado))} · {NAC.linea_user(estado)}"
    from alpha_football import competiciones as K
    return K.linea_estado_user(estado)


def _dibujar_tabla_copa(screen, estado: dict, datos: dict) -> None:
    try:
        if _es_nacional(datos):
            from alpha_football import copas_nacionales as NAC
            from alpha_football.ui import copa_nacional_screen as CNS
            c = NAC.copa_user(estado)
            if not c:
                _vacio(screen, "La copa nacional ya se cerró.")
                return
            M.vineta(screen, R_PANEL)
            M.texto(screen, _linea_copa(estado, datos), (R_PANEL.x + 18, R_PANEL.y + 24), 21, 'negrita', ancla='midleft', ancho=R_PANEL.width - 36)
            CNS._cuadro(screen, estado, c, CNS._equipos(estado),
                        pygame.Rect(R_PANEL.x + 14, R_PANEL.y + 44, R_PANEL.width - 10, R_PANEL.height - 54))
            return
        from alpha_football import competiciones as K
        from alpha_football.ui import copa_screen as CS
        t = K.tipo_copa_user(estado)
        if not t:
            _vacio(screen, "Esta temporada no juegas copa.")
            return
        M.vineta(screen, R_PANEL)
        c, user = K.copa(estado, t), K._nombre_user(estado)
        M.texto(screen, K.linea_estado_user(estado), (R_PANEL.x + 18, R_PANEL.y + 24), 21, 'negrita', ancla='midleft', ancho=R_PANEL.width - 36)
        interior = pygame.Rect(R_PANEL.x + 12, R_PANEL.y + 46, R_PANEL.width - 24, R_PANEL.height - 56)
        if c.get('llaves'):
            CS.dibujar_llaves(screen, interior, c, user, compacto=True)
        elif t == 'champions':
            CS.dibujar_tabla_liga(screen, interior, c, user, compacto=True)
        else:
            CS.dibujar_grupos(screen, interior, c, user, compacto=True, solo=CS.grupo_de(c, user))
    except Exception as e:
        logger.error(f"No se pudo dibujar la tabla de copa del post-partido: {e}")


def _dibujar_resultados(screen, estado: dict, datos: dict) -> None:
    """Los demás partidos de la jornada (liga) o de la fecha (copa); el tuyo resaltado."""
    from alpha_football.ui import torneo as TO
    ref = datos.get('resultados_ref') or {}
    filas = resultados_fecha(estado, ref)
    if not filas:
        _vacio(screen, "No hay otros resultados para mostrar.")
        return
    M.vineta(screen, R_PANEL)
    titulo = f"Jornada {ref['jornada']}" if ref.get('tipo') == 'liga' else "Fecha de copa"
    if _es_nacional(datos):
        from alpha_football import copas_nacionales as NAC
        c = NAC.copa_user(estado)
        titulo = f"{NAC.nombre(c['pais'])} · {c['rondas'][ref['fecha']]['nombre']}" if c else titulo
    M.texto(screen, titulo, (R_PANEL.x + 18, R_PANEL.y + 28), 32, 'titulo', ancla='midleft')
    y0 = R_PANEL.y + 50
    libre = R_PANEL.bottom - 10 - y0
    cols = 1 if len(filas) <= 10 else 2
    por_col = -(-len(filas) // cols)
    fila_h = min(58, libre // por_col)
    ancho = (R_PANEL.width - 36 - (cols - 1) * 24) // cols
    for i, (loc, gl, gv, vis, jugado, mio) in enumerate(filas):
        r = pygame.Rect(R_PANEL.x + 18 + (i // por_col) * (ancho + 24), y0 + (i % por_col) * fila_h, ancho, fila_h)
        color, _s = M.fila(screen, r, mio)
        px, estilo, lado = min(19, fila_h - 5), 'negrita' if mio else 'texto', min(38, fila_h - 6)
        for s, nombre in ((-1, loc), (1, vis)):
            M.insignia(screen, TO.club(estado, nombre) or nombre, (r.centerx + s * (44 + lado // 2), r.centery), lado)
        hueco = 52 + lado
        M.texto(screen, loc, (r.centerx - hueco, r.centery), px, estilo, color, 'midright', ancho // 2 - hueco - 10, 14)
        M.texto(screen, f"{gl} - {gv}" if jugado else "por jugar", r.center, px if jugado else 14, 'negrita', color, 'center')
        M.texto(screen, vis, (r.centerx + hueco, r.centery), px, estilo, color, 'midleft', ancho // 2 - hueco - 10, 14)


def _dibujar_camino(screen, datos: dict) -> None:
    """Las dos canchas, atacando hacia arriba: una flecha por carril, tan alta como lo que se usó."""
    carriles, equipos = datos.get('carriles'), datos.get('equipos')
    if not carriles or not equipos:
        return _vacio(screen, "Este partido no guardó por dónde se jugó.")
    M.vineta(screen, R_PANEL)
    tope = max(1, *(carriles[lado][k][0] for lado in 'lv' for k in (-1, 0, 1)))
    ancho = (R_PANEL.width - 54) // 2
    for i, lado in enumerate('lv'):
        c, eq = carriles[lado], equipos[i]
        x0 = R_PANEL.x + 18 + i * (ancho + 18)
        M.texto(screen, eq.nombre, (x0, R_PANEL.y + 26), 26, 'titulo', ancla='midleft', ancho=ancho - 190)
        total = sum(c[k][0] for k in (-1, 0, 1))
        M.texto(screen, f"{total} {'llegada' if total == 1 else 'llegadas'}", (x0 + ancho, R_PANEL.y + 28), 19, 'negrita', ancla='midright')
        z = pygame.Rect(x0, R_PANEL.y + 46, ancho, 306)
        pygame.draw.rect(screen, M.GRIS_CLARO, z)
        for x in (z.x + z.width // 3, z.x + 2 * z.width // 3):
            for y in range(z.y + 6, z.bottom - 6, 18):
                pygame.draw.line(screen, M.GRIS, (x, y), (x, y + 9), 2)
        area = pygame.Rect(0, 0, z.width // 2, 54)
        area.midtop = z.midtop
        pygame.draw.rect(screen, M.TINTA, area, 2)
        chica = pygame.Rect(0, 0, z.width // 4, 22)
        chica.midtop = z.midtop
        pygame.draw.rect(screen, M.TINTA, chica, 2)
        pygame.draw.rect(screen, M.TINTA, z, 3)
        for n, k in enumerate((-1, 0, 1)):
            llega, tiros, goles = c[k]
            cx, base = z.x + round(z.width * (n + .5) / 3), z.bottom - 62
            if llega:
                alto, g = 36 + round(150 * llega / tope), 15 + round(22 * llega / tope)
                p = base - alto
                forma = [(cx - g, base), (cx - g, p + g * 1.5), (cx - g * 2, p + g * 1.5), (cx, p - g * .7),
                         (cx + g * 2, p + g * 1.5), (cx + g, p + g * 1.5), (cx + g, base)]
                pygame.draw.polygon(screen, M.ROJO if goles else M.TINTA, forma)
                pygame.draw.polygon(screen, M.PAPEL, forma, 4)
                pygame.draw.polygon(screen, M.TINTA, forma, 2)
                M.texto(screen, str(llega), (cx, base - 20), 28, 'titulo', M.PAPEL, 'center')
            else:
                M.texto(screen, "Nada", (cx, base - 20), 17, 'negrita', M.GRIS, 'center')
            M.texto(screen, ("Izquierda", "Centro", "Derecha")[n], (cx, base + 18), 17, 'negrita', ancla='center')
            detalle = f"{tiros} {'tiro' if tiros == 1 else 'tiros'}" + (f", {goles} {'gol' if goles == 1 else 'goles'}" if goles else "")
            M.texto(screen, detalle, (cx, base + 40), 16, 'negrita' if goles else 'texto', M.ROJO if goles else M.TINTA, 'center')
        t = lectura_carriles(c)
        if c['parado']:
            t += f" {c['parado']} {'gol' if c['parado'] == 1 else 'goles'} de balón parado."
        if c['robos']:
            t += f" {c['robos']} {'nació' if c['robos'] == 1 else 'nacieron'} de robar arriba."
        ls, px = M.lineas_que_caben(t, ancho, 18, 'negrita', 2, 15)
        for m, ln in enumerate(ls):
            M.texto(screen, ln, (x0, z.bottom + 24 + m * (px + 5)), px, 'negrita', ancla='midleft', ancho=ancho)


def render(screen, estado: dict, mouse_pos, click_pos, teclas: list) -> Optional[str]:
    """Dibuja el post-partido. Devuelve 'continuar' con Enter/Espacio o CONTINUAR; None si sigue."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        from alpha_football.ui import prensa_overlay as _po      # v0.4.23.0: la conferencia es modal sobre esta vista
        if _po.activo(estado, 'post'):
            _po.manejar(estado, list(teclas or []), click_pos)
            teclas, click_pos = [], None
            if _po.activo(estado, 'post'):       # llena la pantalla: lo de abajo no se ve
                _po.dibujar(screen, estado, mouse_pos)
                return None
        datos = estado.get('postpartido') or {}
        con_tabla = datos.get('modo') != 'amistoso'
        tab = estado.get('postpartido_tab', 'calificaciones')
        visibles = PESTANAS if con_tabla else ('calificaciones', 'camino')
        r_camino = R_TAB_CAMINO if con_tabla else R_TAB_TABLA
        total = max(len(datos.get('filas_l', [])), len(datos.get('filas_v', [])))
        for k in teclas or []:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return 'continuar'
            if k in (pygame.K_LEFT, pygame.K_RIGHT):
                i = visibles.index(tab) if tab in visibles else 0
                tab = visibles[(i + (1 if k == pygame.K_RIGHT else -1)) % len(visibles)]
            elif k == pygame.K_DOWN:
                estado['postpartido_scroll'] = min(max(0, total - FILAS_VISIBLES), estado.get('postpartido_scroll', 0) + 1)
            elif k == pygame.K_UP:
                estado['postpartido_scroll'] = max(0, estado.get('postpartido_scroll', 0) - 1)
        if click_pos:
            if R_CONTINUAR.collidepoint(click_pos):
                return 'continuar'
            if R_TAB_CALIF.collidepoint(click_pos):
                tab = 'calificaciones'
            elif r_camino.collidepoint(click_pos):
                tab = 'camino'
            elif R_TAB_TABLA.collidepoint(click_pos) and con_tabla:
                tab = 'tabla'
            elif R_TAB_RES.collidepoint(click_pos) and con_tabla:
                tab = 'resultados'
        estado['postpartido_tab'] = tab

        M.papel(screen)
        if datos.get('equipos'):
            from alpha_football.ui import partido_visual as PV
            pen = str(datos.get('penales') or '')
            PV.marcador(screen, *datos['equipos'], *datos['marcador'], f"{pen.replace(' ', '')} pen." if pen else "FINAL", ('', ''),
                        datos.get('goles') or ('', ''), rect=R_MARCADOR)
        else:
            M.vineta(screen, R_MARCADOR)
            M.texto(screen, datos.get('titulo', ''), R_MARCADOR.center, 60, 'titulo', ancla='center', ancho=R_MARCADOR.width - 60)
        opciones = [('calificaciones', "Notas", R_TAB_CALIF)]
        if con_tabla:
            opciones += [('tabla', "Tabla" if datos.get('modo') != 'copa' else "Copa", R_TAB_TABLA), ('resultados', "Resultados", R_TAB_RES)]
        opciones.append(('camino', "Por dónde", r_camino))
        M.pestanas(screen, opciones, tab, mouse_pos, 19, 'postpartido')
        if tab == 'camino':
            _dibujar_camino(screen, datos)
        elif tab == 'resultados' and con_tabla:
            _dibujar_resultados(screen, estado, datos)
        elif tab == 'tabla' and con_tabla:
            if datos.get('modo') == 'copa':
                _dibujar_tabla_copa(screen, estado, datos)
            else:
                _dibujar_tabla_liga(screen, estado, datos)
        else:
            _dibujar_calificaciones(screen, estado, datos, estado.get('postpartido_scroll', 0))
        if '_consecuencias' not in datos:
            datos['_consecuencias'] = " · ".join(consecuencias(estado, datos))
        ls, px = M.lineas_que_caben(datos['_consecuencias'], R_CONSECUENCIAS.width - 12, 20, 'negrita', 2, 15)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (R_CONSECUENCIAS.x + 2, R_CONSECUENCIAS.centery + round((i - (len(ls) - 1) / 2) * px * 1.15)), px, 'negrita',
                    ancla='midleft', ancho=R_CONSECUENCIAS.width - 12)
        M.boton(screen, R_CONTINUAR, "Continuar", R_CONTINUAR.collidepoint(mouse_pos), principal=True, px=24)
        return None
    except Exception as e:
        logger.error(f"Error en el post-partido: {e}")
        return 'continuar' if teclas else None
