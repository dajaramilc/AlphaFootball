# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Copas nacionales (pantalla). OFICINA > COPA NACIONAL.
La llave de la copa de cada país (el tuyo por defecto): una columna por ronda, con tu camino en tinta. Abajo, lo
tuyo: próximo cruce, premios y lo que pide la directiva. Al ganarla, un cartel de festejo la primera vez.
← → país · M tu país · ESC volver.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, mundo, navegacion
import logging
from typing import Optional

import pygame

from alpha_football import competiciones as CP, copas_nacionales as NAC
from alpha_football.paises import TIPOS_LIGA, pais_de

logger = logging.getLogger(__name__)

SECCION = 'oficina'

R_VOLVER = pygame.Rect(M.R_VOLVER)
Y_PAISES = 62
R_CABEZA = pygame.Rect(20, 100, 1240, 46)
R_CUADRO = pygame.Rect(20, 150, 1240, 494)
R_PIE = pygame.Rect(20, 650, 1240, 44)
ALTO_CAJA = 46
R_FESTEJO = pygame.Rect(280, 110, 720, 500)
R_CELEBRAR = pygame.Rect(R_FESTEJO.centerx - 150, R_FESTEJO.bottom - 72, 300, 52)


def paises_visibles() -> list:
    return list(TIPOS_LIGA)


def rect_pais(i: int) -> pygame.Rect:
    return pygame.Rect(20 + i * 103, Y_PAISES, 99, 32)


def pais_visto(estado: dict) -> str:
    p = estado.get('copa_nac_pais')
    if p in TIPOS_LIGA:
        return p
    propio = NAC.pais_user(estado)
    return propio if propio in TIPOS_LIGA else TIPOS_LIGA[0]


def festejo_pendiente(estado: dict) -> bool:
    return bool((estado.get('datos_carrera') or {}).get('copa_nac_festejo'))


def _equipos(estado: dict) -> dict:
    return {e.nombre: e for lg in CP._ligas_vivas(estado) for e in (getattr(lg, 'equipos', None) or [])}


def posiciones(c: dict, area: Optional[pygame.Rect] = None) -> list:
    """[[rect de cada cruce] por ronda]: cada caja queda entre las dos que la alimentan."""
    area = area or R_CUADRO
    rondas = c['rondas']
    previa = bool(rondas) and rondas[0]['nombre'] == NAC.PREVIA
    ancho_col = area.width // max(1, len(rondas))
    y0, alto = area.y + 26, area.height - 26
    base = 1 if previa else 0
    n0 = max(1, len(c['cuadro']) // 2)
    paso = alto / n0
    centros: list = [None] * len(rondas)
    centros[base] = [y0 + paso * (k + .5) for k in range(n0)]
    for r in range(base + 1, len(rondas)):
        ant = centros[r - 1]
        centros[r] = [(ant[2 * k] + ant[2 * k + 1]) / 2 for k in range(len(ant) // 2)]
    if previa:
        hueco = {s['previa']: i // 2 for i, s in enumerate(c['cuadro']) if isinstance(s, dict)}
        n = len(rondas[0]['partidos'])
        if len(set(hueco.values())) == n:                      # cada previa frente al cruce que espera
            centros[0] = [centros[base][hueco[k]] for k in range(n)]
        else:
            orden = sorted(range(n), key=lambda k: hueco.get(k, 0))
            centros[0] = [y0 + alto / n * (orden.index(k) + .5) for k in range(n)]
    alto_caja = min(ALTO_CAJA, int(alto / max(1, max(len(x) for x in centros))) - 4)
    return [[pygame.Rect(area.x + r * ancho_col, int(cy - alto_caja / 2), ancho_col - 18, alto_caja)
             for cy in centros[r]] for r in range(len(rondas))]


def _destino(c: dict, r: int, k: int) -> Optional[tuple]:
    """(ronda, cruce, hueco 0/1) al que va el ganador del cruce k de la ronda r."""
    if r >= len(c['rondas']) - 1:
        return None
    if r == 0 and c['rondas'][0]['nombre'] == NAC.PREVIA:
        s = next((i for i, x in enumerate(c['cuadro']) if isinstance(x, dict) and x.get('previa') == k), None)
        return None if s is None else (1, s // 2, s % 2)
    return (r + 1, k // 2, k % 2)


def _previstos(c: dict, r: int, k: int) -> list:
    """Los dos nombres de un cruce todavía sin armar (los que ya se conocen)."""
    previa = c['rondas'][0]['nombre'] == NAC.PREVIA
    base = 1 if previa else 0
    if r == base:
        par = c['cuadro'][2 * k:2 * k + 2]
        return [c['rondas'][0]['partidos'][s['previa']]['ganador'] if isinstance(s, dict) else s for s in par]
    ant = c['rondas'][r - 1]['partidos']
    return [ant[i]['ganador'] if i < len(ant) else None for i in (2 * k, 2 * k + 1)]


def _caja(screen, r: pygame.Rect, nombres: list, p: Optional[dict], user: str, equipos: dict) -> None:
    mio = user in nombres
    mundo.hoja(screen, SECCION, r, M.TINTA if mio else M.PAPEL)
    if mio:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 5, r.height))
    medio = r.height // 2
    pen = (p or {}).get('penales')
    for i, n in enumerate(nombres):
        cy = r.y + medio // 2 + i * medio + 1
        if not n:
            M.texto(screen, "Por definirse", (r.x + 34, cy), 14, 'texto', M.GRIS, 'midleft', r.width - 40, 14)
            continue
        gana = bool(p and p['jugado'] and p['ganador'] == n)
        color = M.PAPEL if mio else M.TINTA
        if p and p['jugado'] and not gana:
            color = M.GRIS_CLARO if mio else M.GRIS
        if equipos.get(n) is not None:
            M.insignia(screen, equipos[n], (r.x + 19, cy), 18)
        ancho = r.width - 34 - (52 if p and p['jugado'] else 8)
        M.texto(screen, n, (r.x + 34, cy), 15, 'negrita' if gana or n == user else 'texto', color, 'midleft', ancho, 14)
        if p and p['jugado']:
            goles = p['gl'] if i == 0 else p['gv']
            txt = f"({pen['a' if i == 0 else 'b']}) {goles}" if pen else str(goles)
            M.texto(screen, txt, (r.right - 8, cy), 16, 'negrita', color, 'midright')


def _linea(screen, a: pygame.Rect, b: pygame.Rect, hueco: int, fuerte: bool) -> None:
    ya = a.centery
    yb = b.y + b.height // 4 + hueco * b.height // 2
    xm = (a.right + b.x) // 2
    ancho = 4 if fuerte else 2
    color = M.TINTA if fuerte else mundo.SOMBRAS[SECCION]
    pygame.draw.lines(screen, color, False, [(a.right, ya), (xm, ya), (xm, yb), (b.x, yb)], ancho)


def _cuadro(screen, estado: dict, c: dict, equipos: dict, area: Optional[pygame.Rect] = None) -> None:
    user, area = NAC._user(estado), area or R_CUADRO
    rects = posiciones(c, area)
    for r, ronda in enumerate(c['rondas']):
        if rects[r]:
            col = pygame.Rect(rects[r][0].x, area.y, rects[r][0].width, 22)
            pygame.draw.rect(screen, M.TINTA, col)
            M.texto(screen, ronda['nombre'], col.center, 17, 'negrita', M.PAPEL, 'center', col.width - 8)
    # las líneas primero (las tuyas al final, encima)
    lineas = []
    for r, ronda in enumerate(c['rondas']):
        for k, p in enumerate(ronda['partidos']):
            d = _destino(c, r, k)
            if d and d[1] < len(rects[d[0]]) and k < len(rects[r]):
                lineas.append((bool(user and p['ganador'] == user), rects[r][k], rects[d[0]][d[1]], d[2]))
    for fuerte, a, b, hueco in sorted(lineas, key=lambda x: x[0]):
        _linea(screen, a, b, hueco, fuerte)
    for r, ronda in enumerate(c['rondas']):
        for k, rect in enumerate(rects[r]):
            p = ronda['partidos'][k] if k < len(ronda['partidos']) else None
            nombres = [p['local'], p['visitante']] if p else _previstos(c, r, k)
            _caja(screen, rect, nombres, p, user, equipos)
    if rects and rects[-1]:
        _trofeo(screen, estado, c, c.get('pais') or pais_visto(estado), rects[-1][0], equipos, area)


def _trofeo(screen, estado: dict, c: dict, pais: str, final: pygame.Rect, equipos: dict,
            area: pygame.Rect = R_CUADRO) -> None:
    """La copa del país encima de la final y, debajo, quién la tiene hoy."""
    from alpha_football import identidad
    from alpha_football.ui import copas
    antes = [h for h in NAC.historial(estado) if h.get('pais') == pais]
    dueno = c.get('campeon') or (antes[-1]['campeon'] if antes else None)
    club = equipos.get(dueno)
    ropa = identidad.de(club or dueno) if dueno else {'principal': M.ROJO, 'secundario': M.PAPEL}
    alto = min(208, final.y - area.y - 58)
    if alto >= 90:
        copa = copas.imagen(copas.codigo('nac', pais), alto, True, 5, ropa['principal'], ropa['secundario'])
        screen.blit(copa, copa.get_rect(midbottom=(final.centerx, final.y - 8)))
    r = pygame.Rect(final.x, final.bottom + 24, final.width, 74)
    if dueno and r.bottom <= area.bottom:
        mundo.hoja(screen, SECCION, r, mundo.NOTA)
        M.insignia(screen, club or dueno, (r.x + 34, r.centery), 48)
        M.texto(screen, "Campeón" if c.get('campeon') else "Defiende el título", (r.x + 66, r.y + 22), 16, 'texto', M.TINTA, 'midleft', r.width - 74)
        M.texto(screen, dueno, (r.x + 66, r.y + 48), 22, 'negrita', M.TINTA, 'midleft', r.width - 74, 14)


def _estado_copa(estado: dict, c: dict, pais: str) -> str:
    if c.get('campeon'):
        return f"Campeón: {c['campeon']}"
    r = next((i for i, x in enumerate(c['rondas']) if not x['partidos'] or not all(p['jugado'] for p in x['partidos'])), 0)
    j = c['fechas_jornada'][r]
    return f"Sigue: {c['rondas'][r]['nombre'].lower()}, tras la jornada {j}"


def _pie(screen, estado: dict, c: Optional[dict], pais: str) -> None:
    mundo.hoja(screen, SECCION, R_PIE)
    x, y = R_PIE.x + 14, R_PIE.centery
    premios = (f"Ganar una ronda: desde {NAC._mm(NAC.premio_ronda(pais, 0))}  ·  Campeón: "
               f"{NAC._mm(NAC.premio_campeon(pais))}")
    mia = NAC.copa_user(estado)
    if mia is not None and mia is c:
        linea = NAC.linea_user(estado)
        r = next((r for r, p in NAC.partidos_user(estado) if not p['jugado']), None)
        f = NAC.fecha(estado, r) if r is not None else None
        if f is not None:
            from alpha_football import calendario as CAL
            linea += f" ({CAL.texto_fecha(f, False)})"
        from alpha_football import directiva as D
        meta = D.definir_objetivo_nacional(estado)
        M.texto(screen, f"Tú: {linea}", (x, y), 18, 'negrita', ancla='midleft', ancho=420)
        M.texto(screen, f"Meta: {meta['texto']}" if meta else "", (x + 440, y), 16, ancla='midleft', ancho=360)
        M.texto(screen, premios, (R_PIE.right - 14, y), 16, ancla='midright', ancho=390)
    else:
        M.texto(screen, premios, (x, y), 17, ancla='midleft', ancho=R_PIE.width - 28)


def _festejo(screen, estado: dict, mouse_pos, equipos: dict) -> None:
    datos = estado['datos_carrera']['copa_nac_festejo']
    mi = estado.get('mi_equipo')
    M.ventana(screen, R_FESTEJO, NAC.nombre(datos['pais']))
    centro = (R_FESTEJO.centerx, R_FESTEJO.y + 190)
    M.velocidad(screen, (R_FESTEJO.x + 6, R_FESTEJO.y + 52, R_FESTEJO.width - 12, 270), (354, 135), 9, 22)
    try:
        from alpha_football.ui import personajes
        j = personajes.figura(mi)
        if j is not None:
            busto = personajes.busto(j, mi.nombre, 240)
            screen.blit(busto, busto.get_rect(midbottom=(centro[0] - 90, R_FESTEJO.y + 322)))
    except Exception as e:
        logger.error(f"copa_nacional_screen: no se pudo dibujar la figura: {e}")
    from alpha_football import identidad
    from alpha_football.ui import copas
    ropa = identidad.de(mi)
    copa = copas.imagen(copas.codigo('nac', datos['pais']), 236, True, 5, ropa['principal'], ropa['secundario'])
    screen.blit(copa, copa.get_rect(center=(centro[0] + 130, centro[1] + 6)))
    M.tira(screen, (R_FESTEJO.x + 40, R_FESTEJO.y + 322, R_FESTEJO.width - 80, 56), M.TINTA, 18)
    M.texto(screen, "¡CAMPEONES!", (R_FESTEJO.centerx, R_FESTEJO.y + 352), 52, 'titulo', M.PAPEL, 'center')
    M.texto(screen, datos['marcador'], (R_FESTEJO.centerx, R_FESTEJO.y + 392), 19, 'negrita', M.TINTA, 'center',
            R_FESTEJO.width - 40)
    M.texto(screen, f"Caen {NAC._mm(datos['premio'])} a la caja y la vitrina deja de dar pena.",
            (R_FESTEJO.centerx, R_FESTEJO.y + 418), 17, 'texto', M.GRIS, 'center', R_FESTEJO.width - 40)
    M.boton(screen, R_CELEBRAR, "A CELEBRAR", R_CELEBRAR.collidepoint(mouse_pos), principal=True, px=24)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    navegacion.propio()      # ← → cambian de país
    try:
        if estado.get('liga') is None or estado.get('mi_equipo') is None:
            return 'league_screen'
        NAC.asegurar(estado)
        mouse_pos = pygame.mouse.get_pos()
        festejo = festejo_pendiente(estado)
        paises = paises_visibles()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            tecla = ev.key if ev.type == pygame.KEYDOWN else None
            if festejo:
                if tecla in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE, pygame.K_SPACE) or (
                        clic and R_CELEBRAR.collidepoint(clic)):
                    estado['datos_carrera'].pop('copa_nac_festejo', None)
                    festejo = False
                continue
            if tecla in (pygame.K_ESCAPE, pygame.K_BACKSPACE) or (clic and R_VOLVER.collidepoint(clic)):
                estado.pop('copa_nac_pais', None)
                return 'league_screen'
            i = paises.index(pais_visto(estado))
            if tecla in (pygame.K_LEFT, pygame.K_RIGHT):
                estado['copa_nac_pais'] = paises[(i + (1 if tecla == pygame.K_RIGHT else -1)) % len(paises)]
            elif tecla == pygame.K_p:
                estado.pop('copa_nac_pais', None)
            elif clic:
                elegido = next((p for k, p in enumerate(paises) if rect_pais(k).collidepoint(clic)), None)
                if elegido:
                    estado['copa_nac_pais'] = elegido

        pais = pais_visto(estado)
        c = NAC.copa(estado, pais)
        equipos = _equipos(estado)
        mundo.fondo(screen, SECCION)
        mi = estado['mi_equipo']
        mundo.cabecera(screen, SECCION, "Copa nacional", mouse_pos,
                   f"Cada país, su copa. Una derrota y a casa.  ·  Temporada {estado.get('temporada', 1)}", mi, r_volver=R_VOLVER)
        for k, p in enumerate(paises):
            r = rect_pais(k)
            M.boton(screen, r, (pais_de(p) or {}).get('nombre', p), r.collidepoint(mouse_pos), marcado=p == pais, px=15)
            if p == NAC.pais_user(estado):
                pygame.draw.rect(screen, M.ROJO, (r.x, r.bottom, r.width, 4))

        titulo = M.texto(screen, NAC.nombre(pais), (R_CABEZA.x, R_CABEZA.centery + 2), 40, 'titulo', mundo.letra(SECCION),
                         'midleft', 520)
        if c is None:
            M.vacio(screen, R_CUADRO, 'copa', "Las bolillas siguen en la urna.",
                    "La copa de este país se sortea al empezar la próxima temporada.")
        else:
            x = titulo.right + 24
            M.texto(screen, _estado_copa(estado, c, pais), (R_CABEZA.right, R_CABEZA.centery), 20, 'negrita', mundo.letra(SECCION),
                    'midright', R_CABEZA.right - x)
            _cuadro(screen, estado, c, equipos)
        _pie(screen, estado, c, pais)
        if festejo:
            _festejo(screen, estado, mouse_pos, equipos)
        return None
    except Exception as e:
        logger.error(f"Error en copa_nacional_screen: {e}", exc_info=True)
        return 'league_screen'
