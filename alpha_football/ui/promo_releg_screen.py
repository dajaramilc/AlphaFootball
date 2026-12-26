# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de Promoción / Relegación (v2.3.3).

Se muestra al FINAL de cada temporada, justo después de avanzarla (ver resumen_temporada_screen).
Lista los equipos que ASCIENDEN de 2ª a 1ª y los que DESCIENDEN de 1ª a 2ª.
Botón "CONTINUAR" (Enter / Space / click) vuelve a la pantalla de liga.

Estado esperado:
    estado['promo_releg_data'] = {
        'ascendidos':  [ {nombre, ovr, division_origen, division_destino}, ... ],
        'descendidos': [ {nombre, ovr, division_origen, division_destino}, ... ],
        'user_ascendio': bool,
        'user_descendio': bool,
    }

Cuando no hay datos en el estado, esta pantalla se salta sin error.
"""
from __future__ import annotations

from alpha_football.ui import navegacion
import logging
import pygame
from typing import Optional

from alpha_football.ciudad import talla_estadio
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui import paginas_temporada as PT

logger = logging.getLogger(__name__)


def rects_promo() -> dict:
    """Rects de la pantalla (los usa también la ayuda H)."""
    return {
        'cabecera': pygame.Rect(20, 14, 1240, 78),
        'ascienden': pygame.Rect(20, 104, 612, 262),
        'descienden': pygame.Rect(648, 104, 612, 262),
        'paises': pygame.Rect(20, 378, 1240, 222),
        'retiros': pygame.Rect(20, 612, 850, 74),
        'continuar': pygame.Rect(886, 612, 374, 74),
    }


def _dato(eq, clave, defecto='?'):
    return eq.get(clave, defecto) if isinstance(eq, dict) else getattr(eq, {'ovr': 'ovr_promedio'}.get(clave, clave), defecto)


def _bando(screen, r: pygame.Rect, estado: dict, titulo: str, clubes: list, sube: bool) -> None:
    """Media pantalla: la escena del que sube (o baja) y los nombres grandes encima."""
    mi = estado.get('mi_equipo')
    nombres = [str(_dato(e, 'nombre')) for e in clubes]
    mio = mi is not None and mi.nombre in nombres
    n = sum(map(ord, ''.join(nombres))) % 97

    def pintar(c):
        if not nombres:
            yo = PT.persona_de(estado, mi) if mi is not None else F.persona({'id': '?', 'dorsal': 9}, '?')
            return L.ESCENAS['centro'](c, yo, yo, 1 + sube, {})
        p = PT.persona_de(estado, mi) if mio else F.persona({'id': (nombres or ['?'])[0], 'dorsal': 2 + n % 21}, (nombres or ['?'])[0])
        return (PT._celebra if sube else PT._se_va)(c, p, n)
    M.vineta(screen, r)
    foto = pygame.Rect(r.right - 292, r.y, 292, r.height)
    L.en_pantalla(screen, foto, ('promo', sube, tuple(nombres), mio), pintar, estadio=talla_estadio(estado, mi) if mio else 'm')
    M.poligono(screen, [(foto.x - 20, r.y + 3), (foto.x + 40, r.y + 3), (foto.x, r.bottom - 4), (foto.x - 20, r.bottom - 4)], M.PAPEL)
    pygame.draw.line(screen, M.TINTA, (foto.x + 40, r.y), (foto.x, r.bottom - 1), M.BORDE)
    M.texto(screen, titulo, (r.x + 18, r.y + 12), 38, 'titulo', ancho=300)
    ancho = r.width - 292 - 26
    if not nombres:
        M.texto(screen, "Nadie. Un año aburrido.", (r.x + 18, r.y + 74), 20, 'texto', M.GRIS, ancho=ancho)
    paso = 94 if len(nombres) <= 2 else 62
    for i, e in enumerate(clubes[:3]):
        y = r.y + 68 + i * paso
        color = M.ROJO if mi is not None and nombres[i] == mi.nombre and not sube else M.TINTA
        ls, px = M.lineas_que_caben(nombres[i], ancho, 34, 'titulo', 2 if paso > 70 else 1, 20)
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (r.x + 18, y + round(k * px * .9)), px, 'titulo', color)
        M.texto(screen, f"Media {_dato(e, 'ovr')}", (r.x + 18, y + round(len(ls) * px * .9) + 4), 17, 'negrita', M.GRIS)


def _texto_retiros(estado: dict) -> tuple:
    """(título, detalle) de los que cuelgan los botines: primero los de tu club."""
    retiros = estado.get('retiros_ultimos') or []
    mios = [r for r in retiros if r.get('es_user')]
    if mios:
        lineas = []
        for r in mios[:2]:
            destino = "llega a la cantera" if r.get('a_cantera') else "entra al primer equipo"
            lineas.append(f"{r['nombre']} ({r['edad']}). {r['regen']} ({r['regen_edad']}, pot. "
                          f"{r['regen_pot']}) {destino}")
        return "Se retiran de tu club", "\n".join(lineas)
    if retiros:
        return f"{len(retiros)} retiros en el mundo", "Cuelgan los botines " + " y ".join(
            f"{r['nombre']} ({r['edad']}, {r['equipo']})" for r in retiros[:2]) + "."
    return "Sin retiros", "Nadie colgó los botines. Las rodillas protestan."


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Quién sube y quién baja. 'league_screen' al continuar (la temporada ya avanzó); None para quedarse."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        data = estado.get('promo_releg_data') or {}
        user_asc, user_des = bool(data.get('user_ascendio')), bool(data.get('user_descendio'))
        rs = rects_promo()
        mouse_pos = pygame.mouse.get_pos()
        seguir = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                seguir = seguir or rs['continuar'].collidepoint(event.pos)
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE):
                seguir = True
        if seguir:
            # la temporada ya avanzó antes de llegar aquí: se vuelve al hub, no al resumen
            estado.pop('promo_releg_data', None)
            (estado.get('datos_carrera') or {}).pop('promo_releg_data', None)
            return "league_screen"

        M.papel(screen)
        cab = rs['cabecera']
        pygame.draw.rect(screen, M.TINTA, cab)
        titulo = "¡Ascendiste a Primera!" if user_asc else "Descendiste a Segunda" if user_des else "Suben y bajan"
        d = M.texto(screen, titulo, (cab.x + 20, cab.centery + 3), 58, 'titulo', M.PAPEL, 'midleft', 620)
        sub = "Tú sigues donde estabas. Mejor eso que un susto."
        if user_asc:
            sub = "Tu plantilla sube de nivel (+3 a +6)"
            if data.get('premio_ascenso_user'):
                sub += f" y cobras ${data['premio_ascenso_user']:,} por el ascenso"
        elif user_des:
            sub = "Tu plantilla baja de nivel (−2 a −5) por el descenso. Toca remar."
        ls, px = M.lineas_que_caben(sub, cab.right - 20 - d.right - 40, 20, 'negrita', 2, 16)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (cab.right - 20, cab.centery + round((i - (len(ls) - 1) / 2) * px * 1.3)), px, 'negrita', M.PAPEL, 'midright')

        _bando(screen, rs['ascienden'], estado, "Suben a Primera", data.get('ascendidos') or [], True)
        _bando(screen, rs['descienden'], estado, "Bajan a Segunda", data.get('descendidos') or [], False)

        r = M.vineta(screen, rs['paises'])
        from alpha_football.paises import PAISES
        nombres_pais = {p['liga_id']: p['nombre'] for p in PAISES}
        filas = [[nombres_pais.get(m.get('tipo'), m.get('tipo', '?')), ", ".join(m.get('ascendidos', [])) or "Nadie",
                  ", ".join(m.get('descendidos', [])) or "Nadie"] for m in (data.get('todos_paises') or [])[:8]]
        tipo = getattr(estado.get('liga'), 'tipo', None)
        mia = next((i for i, m in enumerate((data.get('todos_paises') or [])[:8]) if m.get('tipo') == tipo), -1)
        if filas:
            M.tabla(screen, (r.x + 14, r.y + 4, r.width - 28, 0), [("País", 130, 'izq'), ("Suben", 541, 'izq'), ("Bajan", 541, 'izq')],
                    filas, min(27, (r.height - 34) // len(filas)), 16, mia)
        else:
            yo = PT.persona_de(estado, mi_eq) if (mi_eq := estado.get('mi_equipo')) else F.persona({'id': '?', 'dorsal': 9}, '?')
            L.en_pantalla(screen, r, ('sin_paises', yo.clave), lambda c: L.ESCENAS['hinchada'](c, yo, yo, 2, {}))
            M.etiqueta(screen, "Los demás países siguen jugando", (r.x, r.y), 18)

        r = M.vineta(screen, rs['retiros'])
        titulo, detalle = _texto_retiros(estado)
        t = M.texto(screen, titulo, (r.x + 16, r.centery + 2), 26, 'titulo', ancla='midleft', ancho=230)
        x = max(t.right + 22, r.x + 220)
        ls, px = M.lineas_que_caben(detalle, r.right - x - 14, 18, 'texto', 2, 14)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (x, r.centery + round((i - (len(ls) - 1) / 2) * 24)), px, 'texto', ancla='midleft', ancho=r.right - x - 14)
        M.boton(screen, rs['continuar'], "Continuar", rs['continuar'].collidepoint(mouse_pos), principal=True, px=38, estilo='titulo')
        return None
    except Exception as e:
        logger.error(f"Error en promo_releg_screen: {e}", exc_info=True)
        estado.pop('promo_releg_data', None)          # si algo falla no se queda pegada
        (estado.get('datos_carrera') or {}).pop('promo_releg_data', None)
        return "league_screen"
