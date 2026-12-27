# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ojeador (Pygame)
En cada ventana de mercado el ojeador trae hasta tres fichajes que mejoran los puestos más flojos de tu once y que puedes pagar: tres
expedientes con la foto grapada, a quién le gana de los tuyos y qué riesgo tiene. Con las manos vacías, dice qué línea te urge.
Teclado: ← → informe, Enter negociar, V ficha, F favorito.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import negociacion as N, tratos
from alpha_football.posiciones import puesto_de
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion

logger = logging.getLogger(__name__)


def _rects_tarjetas(n: int) -> list:
    return [pygame.Rect(24 + i * 418, 152, 396, 544) for i in range(n)]


def _rects_fichar(n: int) -> list:
    return [pygame.Rect(r.x + 16, r.bottom - 60, 218, 46) for r in _rects_tarjetas(n)]


def _rects_favorito(n: int) -> list:
    """SEGUIR / DEJAR, al lado de FICHAR."""
    return [pygame.Rect(r.right - 152, r.bottom - 60, 136, 46) for r in _rects_tarjetas(n)]


def _rects_foto(n: int) -> list:
    """La foto grapada: con el control, la puerta a la ficha."""
    return [pygame.Rect(r.x + 24, r.y + 22, 158, 190) for r in _rects_tarjetas(n)]


R_VACIO = pygame.Rect(24, 118, 700, 578)          # el ojeador, de vuelta sin nada
R_LINEAS = pygame.Rect(744, 118, 512, 578)        # lo que te urge
LINEAS = (('POR', "Arqueros"), ('DEF', "Defensas"), ('MED', "Medios"), ('DEL', "Delanteros"))


def rects_lineas(n: int = 4) -> list:
    return [pygame.Rect(R_LINEAS.x + 16, R_LINEAS.y + 98 + i * 118, R_LINEAS.width - 32, 108) for i in range(n)]


def _favorito(estado: dict, jugador) -> None:
    """v0.4.27.0: agrega o quita de favoritos (el mismo sistema del buscador; sin duplicar)."""
    from alpha_football.ui.ficha_jugador import alternar_favorito
    texto = alternar_favorito(estado, jugador)
    if texto:
        estado['ojeador_msg'] = (texto, pygame.time.get_ticks() + 3000, 'verde')


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _ver_ficha(estado: dict, rec: tuple) -> None:
    j, club, _et, precio, _m = rec
    MC.abrir_ficha(estado, j, club, f"Precio {MC.M_dinero(precio)}")


def riesgos(estado: dict, j, precio: int, club=None) -> list:
    """[(qué, nivel, detalle)] para decidir: edad, precio contra tu caja y contrato. Solo informa."""
    mi = estado.get('mi_equipo')
    caja = max(1, int(getattr(mi, 'balance', 0) or 0))
    pct = round(precio * 100 / caja)
    edad = "Alto" if j.edad >= 32 else "Medio" if j.edad >= 29 else "Bajo"
    plata = "Alto" if pct > 60 else "Medio" if pct > 30 else "Bajo"
    r = [("Edad", edad, f"{j.edad} años" + (", ya cruje" if edad == "Alto" else "")),
         ("Precio", plata, f"se lleva el {pct}% de tu caja")]
    try:
        from alpha_football.voluntad import opinion
        op = opinion(estado, j, club)
        r.append(("Ganas", "Alto" if not op['quiere'] or op['exigencia'] >= 1.5 else
                  "Medio" if op['exigencia'] > 1.05 else "Bajo", op['texto'][0].lower() + op['texto'][1:]))
    except Exception as e:
        logger.error(f"No se pudo saber si quiere venir: {e}")
    anios = int(getattr(j, 'contrato_anios', 0) or 0)
    try:
        sueldo = f"pide {MC.M_dinero(N.salario_pedido(j, 'fichaje', 2.0, estado=estado, club=club))} al año"
    except Exception as e:
        logger.error(f"No se pudo calcular el sueldo que pide: {e}")
        sueldo = "sueldo por negociar"
    r.append(("Contrato", "Bajo" if anios == 1 else "Medio", (f"le queda {anios} año{'s' if anios != 1 else ''}, "
                                                              if anios else "") + sueldo))
    return r


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    destino = _render(screen, estado)
    if destino is not None:
        estado.pop('_ojeador_recs', None)    # al volver a entrar se recalcula (pudo cambiar el mercado)
    return destino


def _riesgos(estado: dict, j, precio: int, club=None) -> list:
    """Los riesgos de cada informe, calculados una vez."""
    clave = (id(j), precio, int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0))
    cache = estado.setdefault('_ojeador_riesgos', {})
    if clave not in cache:
        if len(cache) > 12:
            cache.clear()
        cache[clave] = riesgos(estado, j, precio, club)
    return cache[clave]


def _peores(mi) -> list:
    """[(línea, nombre, media del más flojo)], la que más urge primero."""
    peor = N.necesidades(mi)
    return sorted(((c, t, peor[c]) for c, t in LINEAS if c in peor), key=lambda x: x[2])


def _buscar_linea(estado: dict, linea: str) -> str:
    """Abre Negociar con esa línea puesta de filtro."""
    from alpha_football.ui import buscador_screen as B
    b = B._estado_busq(estado)
    b['filtros'] = dict(B.FILTROS_BASE, pos=linea)
    b.update(buscado=True, sel=0, scroll=0)
    estado.pop('busq_resultados', None)
    return 'buscador_screen'


# ════════════════════════════════════════════════════════════ dibujo
def _foto(screen, r: pygame.Rect, estado: dict, j, club, giro: float, dx: int) -> None:
    """La foto grapada a la carpeta, un poco torcida."""
    s = pygame.Surface((r.width + 12, r.height + 12), pygame.SRCALPHA)
    s.fill(M.PAPEL)
    MC.cara(s, (6, 6, r.width, r.height), estado, j, club, 1.04, dx)
    pygame.draw.rect(s, M.TINTA, s.get_rect(), 2)
    s = pygame.transform.rotozoom(s, giro, 1)
    screen.blit(s, s.get_rect(center=r.center))
    x, y = r.x + 34, r.y - 14
    pygame.draw.lines(screen, M.TINTA, False, [(x, y + 34), (x, y), (x + 13, y), (x + 13, y + 26), (x + 5, y + 26), (x + 5, y + 8)], 3)


def _semaforo(screen, x: int, yc: int, nivel: str) -> None:
    n = {"Bajo": 1, "Medio": 2, "Alto": 3}[nivel]
    for k in range(3):
        c = pygame.Rect(x + k * 18, yc - 9, 15, 18)
        pygame.draw.rect(screen, (M.ROJO if n == 3 else M.TINTA) if k < n else (214, 186, 124), c)


def _dibujar_informe(screen, estado: dict, n: int, rec: tuple, caja: pygame.Rect, mouse_pos) -> None:
    j, club, etiqueta, precio, motivo = rec
    k = MC.entrada(estado, f'informe{n}', id(j), 220 + n * 90)
    mundo.carpeta(screen, MC.SECCION, caja, f"Informe {n + 1}")
    foto = _rects_foto(n + 1)[n]
    _foto(screen, foto, estado, j, club, (2.5, -2, 1.5)[n % 3], round((1 - k) * 40))
    x, y = foto.right + 24, caja.y
    w = caja.right - 14 - x
    M.texto(screen, j.nombre, (x, y + 24), 18, 'negrita', (92, 70, 30), 'midleft', w, 14)
    MC.nombre(screen, j.apellido or j.nombre, (x, y + 50), 36, 'titulo', ancla='midleft', ancho=w, minimo=18)
    dx = 0
    if club is not None:
        M.insignia(screen, club, (x + 17, y + 88), 36)
        dx = 42
    ls, px = M.lineas_que_caben(getattr(club, 'nombre', 'Agente libre'), w - dx, 17, 'negrita', 2, 14)
    for i, t in enumerate(ls):
        M.texto(screen, t, (x + dx, y + 88 + round((i * 2 - len(ls) + 1) * 9)), px, 'negrita', ancla='midleft', ancho=w - dx)
    M.texto(screen, ", ".join(t for t in (puesto_de(j), f"{j.edad} años", etiqueta if club else '') if t), (x, y + 122), 17, ancla='midleft', ancho=w, minimo=14)
    d = M.texto(screen, j.overall, (x, y + 166), 70, 'titulo', ancla='midleft')
    d = M.texto(screen, getattr(j, 'potencial', 0) or '?', (d.right + 12, y + 172), 46, 'titulo', MC.AZUL, 'midleft')
    M.texto(screen, "techo", (d.right + 6, y + 182), 16, 'negrita', MC.AZUL, 'midleft', caja.right - d.right - 10)
    M.texto(screen, MC.M_dinero(precio), (x, y + 212), 30, 'titulo', ancla='midleft', ancho=w)
    # el porqué
    x, w = caja.x + 16, caja.width - 32
    porque = pygame.Rect(caja.x, y + 238, caja.width, 82)
    pygame.draw.rect(screen, M.TINTA, porque)
    M.texto(screen, MC.comparacion(estado, j)[0], (x, porque.y + 22), 28, 'titulo', M.PAPEL, 'midleft', w, 17)
    ls, px = M.lineas_que_caben(motivo, w, 17, 'texto', 2, 14)
    for i, t in enumerate(ls):
        M.texto(screen, t, (x, porque.y + 48 + i * 19), px, 'texto', MC.AZUL_CLARO, 'midleft', w)
    # el riesgo
    for i, (que, nivel, detalle) in enumerate(_riesgos(estado, j, precio, club)):
        yc = porque.bottom + 22 + i * 36
        M.texto(screen, que, (x, yc), 17, 'negrita', ancla='midleft')
        _semaforo(screen, x + 76, yc, nivel)
        ls, px = M.lineas_que_caben(detalle, w - 142, 16, 'texto', 2, 14)
        for m, t in enumerate(ls):
            M.texto(screen, t, (x + 142, yc + round((m * 2 - len(ls) + 1) * 8.5)), px, 'texto', M.ROJO if nivel == "Alto" else M.TINTA, 'midleft', w - 142)


def _dibujar_hueco(screen, estado: dict, r: pygame.Rect) -> None:
    """Menos de tres informes: el ojeador ocupa lo que sobra."""
    mundo.hoja(screen, MC.SECCION, r, mundo.MANILA)
    MC.escena_ojeador(screen, estado, r, 50, 340 if r.width > 500 else 240)
    M.texto(screen, "El resto no valía la gasolina", (r.centerx, r.y + 440), 34, 'titulo', ancla='center', ancho=r.width - 32, minimo=20)
    M.texto(screen, "Con más plata mira más lejos.", (r.centerx, r.y + 476), 19, 'negrita', ancla='center', ancho=r.width - 32, minimo=14)


def _dibujar_vacio(screen, estado: dict, mi, mouse_pos) -> None:
    r = mundo.hoja(screen, MC.SECCION, R_VACIO, mundo.MANILA)
    MC.escena_ojeador(screen, estado, r, 40, 380)
    M.texto(screen, "Volvió con las manos vacías", (r.centerx, r.y + 466), 44, 'titulo', ancla='center', ancho=r.width - 40)
    M.texto(screen, "Nadie mejora tu once con esta plata. Vende algo o espera la próxima ventana.", (r.centerx, r.y + 508), 19, 'negrita', ancla='center',
            ancho=r.width - 40, minimo=15)
    c = mundo.hoja(screen, MC.SECCION, R_LINEAS)
    M.texto(screen, "Eso sí, te urge esto", (c.x + 16, c.y + 34), 36, 'titulo', ancla='midleft', ancho=c.width - 32)
    M.texto(screen, "La media del más flojo de cada línea. Toca una para buscar.", (c.x + 16, c.y + 68), 17, 'negrita', ancla='midleft', ancho=c.width - 32, minimo=14)
    for i, ((_c, t, media), f) in enumerate(zip(_peores(mi), rects_lineas())):
        encima = f.collidepoint(mouse_pos)
        pygame.draw.rect(screen, MC.CELESTE if encima else mundo.NOTA if i == 0 else M.TONO, f)
        M.texto(screen, media, (f.x + 58, f.centery + 2), 64, 'titulo', M.ROJO if i == 0 and not encima else M.TINTA, 'center')
        M.texto(screen, t, (f.x + 122, f.y + 38), 32, 'titulo', ancla='midleft')
        pista = pygame.Rect(f.x + 122, f.y + 66, f.width - 140, 16)
        pygame.draw.rect(screen, M.PAPEL, pista)
        pygame.draw.rect(screen, M.TINTA, (pista.x, pista.y, round(pista.width * media / 99), pista.height))


def _render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    if not estado.get('ficha_mercado'):
        navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        # recorrer las 16 ligas cada frame era caro: se calcula una vez al entrar a la pantalla
        # (se invalida sola si cambia la ventana, el presupuesto o la plantilla)
        eventos = list(pygame.event.get())
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        destino, eventos = MC.atender(estado, 'ojeador_screen', eventos)   # antes del foco propio: Tab es de pestañas
        if destino:
            return destino
        clave_cache = (tuple(N._clave_ventana(estado)), int(mi.balance), len(mi.jugadores))
        cache = estado.get('_ojeador_recs')
        if not cache or cache[0] != clave_cache:
            cache = estado['_ojeador_recs'] = (clave_cache, N.recomendaciones_ojeador(estado))
        recs = cache[1]
        mouse_pos = pygame.mouse.get_pos()
        from alpha_football.ui.foco import traducir_eventos, marcar   # v4.2.0: teclado
        lineas = _peores(mi) if not recs else []
        rects_foco = (list(_rects_fichar(len(recs))) if recs else rects_lineas(len(lineas))) + [_volver()] + _rects_foto(len(recs))
        foco, eventos = traducir_eventos(estado, 'foco_ojeador', rects_foco, eventos)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                return 'league_screen'
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_f:      # v0.4.27.0: F = favorito de la tarjeta con foco
                if foco < len(recs):
                    _favorito(estado, recs[foco][0])
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_v and foco < len(recs):
                _ver_ficha(estado, recs[foco])
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if _volver().collidepoint(ev.pos):
                    return 'league_screen'
                en_favorito = next((i for i, r in enumerate(_rects_favorito(len(recs))) if r.collidepoint(ev.pos)), None)
                if en_favorito is not None:
                    _favorito(estado, recs[en_favorito][0])
                    continue
                for (j, club, _et, precio, _m), r in zip(recs, _rects_fichar(len(recs))):
                    if r.collidepoint(ev.pos):
                        # v2.9.0: se negocia con el club y con el jugador.
                        return N.iniciar_negociacion(estado, j, club, 'fichaje', 'ojeador_screen')
                for (linea, _t, _m), r in zip(lineas, rects_lineas()):
                    if r.collidepoint(ev.pos):
                        return _buscar_linea(estado, linea)
                for i, r in enumerate(_rects_tarjetas(len(recs))):
                    if r.collidepoint(ev.pos):
                        estado['foco_ojeador'] = foco = i
                        _ver_ficha(estado, recs[i])

        MC.cabecera(screen, estado, 'ojeador_screen', mouse_pos, _volver())
        if not recs:
            _dibujar_vacio(screen, estado, mi, mouse_pos)
        for n, (rec, caja, bf, bs) in enumerate(zip(recs, _rects_tarjetas(len(recs)), _rects_fichar(len(recs)), _rects_favorito(len(recs)))):
            _dibujar_informe(screen, estado, n, rec, caja, mouse_pos)
            M.boton(screen, bf, "CONTINUAR" if tratos.vivo(estado, rec[0], 'fichaje') else "FICHAR", bf.collidepoint(mouse_pos), principal=n == foco)
            fav = N.es_favorito(estado, rec[0])
            M.boton(screen, bs, "★ DEJAR" if fav else "☆ SEGUIR", bs.collidepoint(mouse_pos), marcado=fav)
        if 0 < len(recs) < 3:
            libre = _rects_tarjetas(3)[len(recs)].move(0, -34)
            _dibujar_hueco(screen, estado, libre.union(_rects_tarjetas(3)[-1]))
        if not estado.get('ficha_mercado'):
            marcar(screen, rects_foco[foco])
        msg = estado.get('ojeador_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (M.ANCHO // 2, 668), msg[2] == 'rojo')
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en ojeador_screen: {e}", exc_info=True)
        return 'league_screen'
