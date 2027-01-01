# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ficha del jugador
La misma ficha en todo el juego: `dibujar_ficha` se acomoda al sitio que le den.
- Tarjeta (PLANTILLA, NEGOCIAR, FAVORITOS, OFERTAS, CANTERA): lo que se mira de un vistazo.
- Ficha grande (desde ANCHO_GRANDE): el dibujo con dorsal, la canchita con lo que rinde en cada puesto, los
  atributos, la temporada y el contrato. `dibujar_ventana` la abre encima de una pantalla con sus acciones y
  `accion_ventana` dice cuál se pulsó.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import posiciones as PS
from alpha_football.cantera_vida import pot_texto
from alpha_football.ui import explicaciones as EXP, flecha_forma as FF, manga as M, navegacion, personajes
from alpha_football.ui.theme import draw_text, get_font

logger = logging.getLogger(__name__)

ANCHO_GRANDE = 900
R_GRANDE = pygame.Rect(30, 24, 1220, 664)
ALTO_BOTON = 44
R_COMPARAR = pygame.Rect(R_GRANDE.right - 168, R_GRANDE.y + 10, 154, 32)   # en la cabecera de la ventana
R_HINCHADA = R_COMPARAR.move(-R_COMPARAR.width - 8, 0)       # camisetas y cariño (estatus_ventana)
NOMBRE_ATRIBUTO = (('ataque', "Ataque"), ('defensa', "Defensa"), ('fisico', "Físico"), ('tecnica', "Técnica"),
                   ('mental', "Mental"), ('penales', "Penales"), ('resistencia', "Resistencia"))
EFECTO_RASGO = {'regateador': "+15 % atacando, -5 de resistencia", 'lider': "+8 % defendiendo",
                'rustico': "+20 % defendiendo, +8 de resistencia",
                'pulmon_de_hierro': "+5 % atacando, +15 de resistencia"}
# dónde va cada puesto en la canchita (fracción del ancho y del alto; se ataca hacia arriba)
SITIOS = {'POR': (.50, .92), 'DFC': (.50, .77), 'LI': (.13, .75), 'LD': (.87, .75), 'CAI': (.13, .59), 'CAD': (.87, .59),
          'MCD': (.50, .62), 'MC': (.50, .47), 'MI': (.13, .43), 'MD': (.87, .43), 'MCO': (.50, .32),
          'EI': (.13, .22), 'ED': (.87, .22), 'SD': (.36, .18), 'DC': (.62, .09)}
LEYENDA = (('natural', "El suyo"), ('secundario', "También"), ('amarillo', "Cumple"), ('naranja', "Sufre"),
           ('rojo', "Un drama"))


# ════════════════════════════════════════════════════════════ datos

def _valor(j) -> int:
    v = int(getattr(j, 'valor', 0) or 0)
    # v0.4.27.0: el lesionado vale menos; el valor guardado puede ser anterior a la lesión (se sincroniza por día)
    if v <= 0 or int(getattr(j, 'lesion_dias', 0) or 0) > 0:
        try:
            from alpha_football.market import calcular_valor
            v = int(calcular_valor(j))
        except Exception:
            v = 0
    return v


def dinero_corto(v) -> str:
    v = int(v or 0)
    return f"${v / 1_000_000:.1f}M" if abs(v) >= 1_000_000 else f"${v / 1000:.0f}K"


def _ajustar(texto: str, ancho: int) -> str:
    """Recorta `texto` (con …) para que entre en `ancho` píxeles con la fuente chica."""
    return M.recortar(texto, get_font('sm'), ancho)


def textos_contrato(j) -> tuple:
    """(línea de contrato, línea de cláusula, color). v4.8.0: sin salario ni años (canteranos) = sin contrato."""
    from alpha_football.negociacion import dinero_exacto
    anios = int(getattr(j, 'contrato_anios', 0) or 0)
    if anios <= 0 and int(getattr(j, 'salario', 0) or 0) <= 0:
        return "Sin contrato", "Cláusula —", 'blanco'
    contrato = f"Contrato {anios} año{'s' if anios != 1 else ''}  ·  {dinero_exacto(getattr(j, 'salario', 0))}/año"
    return contrato, f"Cláusula {dinero_exacto(getattr(j, 'clausula', 0))}", 'rojo' if anios <= 1 else 'blanco'


def texto_rasgo(j) -> str:
    from alpha_football.entrenamiento import RASGOS
    r = getattr(j, 'rasgo', None)
    return RASGOS.get(r, str(r).replace('_', ' ').capitalize()) if r else ""


def texto_personalidad(j) -> str:
    from alpha_football.vestuario import PERSONALIDAD_TXT
    return PERSONALIDAD_TXT.get(getattr(j, 'personalidad', ''), "Normal")


def _estado_activo() -> dict:
    from alpha_football import market
    return market.ACTIVE_ESTADO or {}


_EQUIPO_DE: dict = {}         # id(jugador) -> su equipo: se comprueba al usarlo


def equipo_de(j, club=None):
    """El equipo del jugador: `club` si ya es un equipo; si es un nombre (o nada), se busca en la partida."""
    if hasattr(club, 'jugadores'):
        return club
    eq = _EQUIPO_DE.get(id(j))
    if eq is not None and any(x is j for x in eq.jugadores):
        return eq
    try:
        from alpha_football.prestamos import _equipos
        eq = next((e for e in _equipos(_estado_activo()) if any(x is j for x in e.jugadores)), None)
    except Exception as e:
        logger.error(f"No se pudo buscar el club de {getattr(j, 'apellido', '?')}: {e}")
        eq = None
    if len(_EQUIPO_DE) > 200:
        _EQUIPO_DE.clear()
    if eq is not None:
        _EQUIPO_DE[id(j)] = eq
    return eq


def es_capitan(j, equipo) -> bool:
    from alpha_football import capitan
    return equipo is not None and capitan.de(equipo) is j


def dorsal_de(j, equipo) -> str:
    """El dorsal como texto ('' si no juega en ningún club o es de la cantera)."""
    if equipo is None or not any(x is j for x in equipo.jugadores):
        return ''
    if not (getattr(j, 'dorsal', 0) and getattr(j, 'dorsal_club', '') == equipo.nombre):
        from alpha_football.identidad import dorsales
        dorsales(equipo)
    return str(j.dorsal or '')


def _goles(j) -> int:
    try:   # v0.4.11.0: liga + copa (la ficha no recibe el estado: usa el de la partida activa)
        from alpha_football.competiciones import goles_totales
        return goles_totales(_estado_activo(), j)
    except Exception:
        return int(getattr(j, 'goles', 0) or 0)


def _texto_lesion_ficha(j) -> str:
    dias = int(getattr(j, 'lesion_dias', 0) or 0)
    if dias <= 0:
        return ""
    try:   # v0.4.27.0: la lesión a la vista (y de paso, que por eso vale menos)
        from alpha_football.energia import texto_lesion
        from alpha_football.market import descuento_por_lesion
        baja = int(round(descuento_por_lesion(dias) * 100))      # el % real según los días que faltan
        return f"LESIONADO — {texto_lesion(dias)}" + (f" · vale {baja}% menos" if baja >= 1 else "")
    except Exception as e_les:
        logger.error(f"No se pudo armar el texto de la lesión: {e_les}")
        return f"LESIONADO — {dias} días"


# ════════════════════════════════════════════════════════════ piezas

def chip_puesto(screen, rect, puesto: str) -> None:
    """El puesto exacto, con la tinta de su línea: arqueros en papel, defensas en negro, medios en gris oscuro y
    delanteros en gris claro."""
    r = pygame.Rect(rect)
    linea = PS.PUESTOS.get(puesto, ("", puesto))[1]
    fondo, letra = {'POR': (M.PAPEL, M.TINTA), 'DEF': (M.TINTA, M.PAPEL), 'MED': (M.GRIS, M.PAPEL),
                    'DEL': (M.PISTA, M.TINTA)}.get(linea, (M.PAPEL, M.TINTA))
    pygame.draw.rect(screen, fondo, r)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE_FINO)
    M.texto(screen, puesto, r.center, 16, 'negrita', letra, 'center', r.width - 6)


def _casilla(screen, r: pygame.Rect, valor, nombre: str, tinta: bool = False, px: int = 28) -> None:
    """Un dato grande con su nombre debajo."""
    pygame.draw.rect(screen, M.TINTA if tinta else M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE_FINO)
    color = M.PAPEL if tinta else M.TINTA
    M.texto(screen, valor, (r.centerx, r.y + (r.height - 16) // 2 + 1), px, 'titulo', color, 'center', r.width - 10, 16)
    M.texto(screen, nombre, (r.centerx, r.bottom - 12), 14, 'texto', color, 'center', r.width - 8)


def _retrato(screen, r: pygame.Rect, j, equipo, club) -> None:
    """El dibujo de tinta del jugador, con la camiseta de su club, sobre trama."""
    nombre = getattr(equipo, 'nombre', None) or (club if isinstance(club, str) else '')
    pygame.draw.rect(screen, M.TONO, r)
    M.trama(screen, r, [(r.width, 0), (r.width, r.height), (0, r.height)], 8, 1.3, (120, 120, 120))
    try:
        s = personajes.busto(j, nombre, r.height - 8, personajes.salto_guardado(_estado_activo(), j))
        antes = screen.get_clip()
        screen.set_clip(r.clip(antes) if antes else r)
        screen.blit(s, s.get_rect(midbottom=(r.centerx, r.bottom)))
        screen.set_clip(antes)
    except Exception as e:
        logger.error(f"No se pudo dibujar el retrato de {getattr(j, 'apellido', '?')}: {e}")
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _barras(j) -> list:
    """[(nombre, valor, máximo)] de los atributos y el estado físico."""
    out = [(t, int(getattr(j, a, 50) or 0), 99) for a, t in NOMBRE_ATRIBUTO]
    return out + [("Energía", int(getattr(j, 'energia', 100)), 100), ("Moral", int(getattr(j, 'moral', 70)), 100)]


def _barra(screen, x: int, y: int, ancho: int, dato: tuple, etiqueta: int, px: int = 16, alto: int = 9) -> None:
    nombre, valor, maximo = dato
    M.texto(screen, nombre, (x, y), px, ancla='midleft', ancho=etiqueta - 6)
    M.barra(screen, (x + etiqueta, y - alto // 2, ancho - etiqueta - 32, alto), valor, maximo, M.color_energia(valor) if nombre == "Energía" else None)
    M.texto(screen, valor, (x + ancho, y), px + 1, 'negrita', ancla='midright')


def _explicar_barra(nombre: str, x: int, y: int, ancho: int) -> None:
    clave = {"Energía": 'energia', "Moral": 'moral'}.get(nombre)
    if clave:
        EXP.registrar((x, y - 11, ancho, 22), clave)


def color_puesto(j, puesto: str) -> str:
    """'natural', 'secundario', 'amarillo', 'naranja' o 'rojo': lo que rinde ahí."""
    if puesto == PS.puesto_de(j):
        return 'natural'
    return PS.color(PS.rendimiento(j, puesto)) or 'secundario'


_TINTAS = {'natural': (M.TINTA, M.PAPEL), 'secundario': (M.PAPEL, M.TINTA), 'amarillo': (PS.RGB['amarillo'], M.TINTA),
           'naranja': (PS.RGB['naranja'], M.TINTA), 'rojo': (M.ROJO, M.PAPEL)}


MARCAS = {'amarillo': 1, 'naranja': 2, 'rojo': 3}     # daltónicos: tantos puntos como peor le va


def _marcar(s, chip: pygame.Rect, color: str) -> None:
    for i in range(MARCAS.get(color, 0)):
        centro = (chip.centerx + (i * 2 - MARCAS[color] + 1) * 5, chip.y)
        pygame.draw.circle(s, M.PAPEL, centro, 5)
        pygame.draw.circle(s, M.TINTA, centro, 4)


def canchita(screen, rect, j) -> None:
    """Los quince puestos en una cancha, cada uno del color de lo que rinde el jugador ahí."""
    r = pygame.Rect(rect)
    colores = tuple((p, color_puesto(j, p)) for p in PS.PUESTOS)

    def crear():
        s = pygame.Surface(r.size)
        s.fill(M.PAPEL)
        w, h = r.size
        M.poligono(s, [(w * .7, 0), (w, 0), (w, h), (w * .4, h)], M.TONO)
        lado = pygame.Rect(8, 8, w - 16, h - 16)
        for caja in (lado, (w // 2 - 76, 8, 152, h * .14), (w // 2 - 76, h - 8 - h * .14, 152, h * .14)):
            pygame.draw.rect(s, M.GRIS, caja, 1)
        pygame.draw.line(s, M.GRIS, (8, h // 2), (w - 9, h // 2))
        pygame.draw.circle(s, M.GRIS, (w // 2, h // 2), h // 8, 1)
        for p, c in colores:
            fx, fy = SITIOS[p]
            fondo, letra = _TINTAS[c]
            grande = c in ('natural', 'secundario')
            chip = pygame.Rect(0, 0, 56 if grande else 48, 28 if grande else 24)
            chip.center = (round(w * fx), round(h * fy))
            pygame.draw.rect(s, M.PAPEL, chip.inflate(4, 4))
            pygame.draw.rect(s, fondo, chip)
            pygame.draw.rect(s, M.TINTA, chip, 3 if grande else 1)
            M.texto(s, p, chip.center, 18 if grande else 15, 'negrita', letra, 'center')
            if M.LECTURA['daltonicos']:
                _marcar(s, chip, c)
        pygame.draw.rect(s, M.TINTA, s.get_rect(), M.BORDE_FINO)
        return s
    screen.blit(M.capa(('canchita', r.size, colores), crear), r.topleft)


def _leyenda(screen, x: int, y: int, ancho: int) -> None:
    fuente = M.fuente(15)
    anchos = [fuente.size(t)[0] + 19 for _c, t in LEYENDA]
    hueco = max(4, (ancho - sum(anchos)) // (len(LEYENDA) - 1))     # cada una ocupa lo suyo: nada se recorta
    cx = x
    for (c, t), w in zip(LEYENDA, anchos):
        r = pygame.Rect(cx, y - 7, 14, 14)
        cx += w + hueco
        pygame.draw.rect(screen, _TINTAS[c][0], r)
        pygame.draw.rect(screen, M.TINTA, r, M.BORDE_FINO)
        if M.LECTURA['daltonicos']:
            _marcar(screen, r, c)
        M.texto(screen, t, (r.right + 5, y), 15, ancla='midleft', ancho=x + ancho - r.right - 5)


# ════════════════════════════════════════════════════════════ la ficha

def dibujar_ficha(screen, rect: pygame.Rect, j, estado_txt: str = "", extra: Optional[list] = None, club=None,
                  libre: int = 0, hueco_cab: int = 0) -> int:
    """Dibuja la ficha de `j` dentro de `rect` (tarjeta, o grande si el rect lo es). Retorna la y final.
    `extra`: líneas [(texto, color)] al final (p. ej. amarillas). `club`: su equipo o el nombre; sin él se busca.
    `libre`: píxeles de abajo que se quedan sin tocar (ahí van los botones de cada pantalla)."""
    global _marco
    rect = _marco = pygame.Rect(rect)
    try:
        equipo = equipo_de(j, club)
        if rect.width >= ANCHO_GRANDE:
            return _grande(screen, rect, j, estado_txt, extra or [], equipo, club, libre, hueco_cab)
        return _tarjeta(screen, rect, j, estado_txt, extra or [], equipo, club, libre)
    except Exception as e:
        logger.error(f"Error al dibujar la ficha del jugador: {e}", exc_info=True)
        return rect.y


def _tarjeta(screen, rect, j, estado_txt, extra, equipo, club, libre) -> int:
    from alpha_football import forma as FO
    M.vineta(screen, rect)
    x, ancho, tope = rect.x + 14, rect.width - 28, rect.bottom - 10 - libre
    foto = pygame.Rect(x, rect.y + 14, 104, 110)
    _retrato(screen, foto, j, equipo, club)
    if es_capitan(j, equipo):
        EXP.registrar(M.etiqueta(screen, "Capitán", (foto.x + 4, foto.y + 4), 14), 'capitan')
    x1, derecha = foto.right + 14, rect.right - 14
    dorsal = dorsal_de(j, equipo)
    fin = derecha
    if dorsal:
        fin = M.texto(screen, dorsal, (derecha, rect.y + 32), 44, 'titulo', ancla='midright').x - 10
    M.texto(screen, f"{j.nombre} {j.apellido}", (x1, rect.y + 31), 30, 'titulo', ancla='midleft', ancho=fin - x1, minimo=18)
    puesto = PS.puesto_de(j)
    chip_puesto(screen, (x1, rect.y + 51, 48, 24), puesto)
    EXP.registrar((x1, rect.y + 51, 48, 24), 'puesto')
    datos = f"{j.edad} años" + (f", {j.nacionalidad}" if getattr(j, 'nacionalidad', '') else "")
    M.texto(screen, datos, (x1 + 58, rect.y + 63), 17, ancla='midleft', ancho=derecha - x1 - 58)
    sec = PS.secundarios_de(j)
    M.texto(screen, f"También: {', '.join(sec)}" if sec else PS.PUESTOS[puesto][0], (x1, rect.y + 90), 16,
            color=M.GRIS, ancla='midleft', ancho=derecha - x1)
    if estado_txt:
        M.texto(screen, estado_txt, (x1, rect.y + 113), 16, 'negrita', ancla='midleft', ancho=derecha - x1)
    y = foto.bottom + 8
    lesion = _texto_lesion_ficha(j)
    if lesion:
        draw_text(screen, _ajustar(lesion, ancho), (x, y), size='sm', color='rojo')
        y += 26
    w = (ancho - 18) // 4
    nivel = FO.nivel(j)
    for i, (v, t) in enumerate(((j.overall, "Media"), (pot_texto(j), "Potencial"),
                                (dinero_corto(_valor(j)), "Valor"), (FO.TEXTO[nivel].capitalize(), "Forma"))):
        caja = pygame.Rect(x + i * (w + 6), y, w, 52)
        _casilla(screen, caja, v, t, tinta=i == 0)
        if t in ("Media", "Potencial", "Forma"):
            EXP.registrar(caja, t.lower())
        if t == "Forma":
            FF.poner(screen, j, (caja.right - 16, caja.bottom - 12), 15)
    y += 70
    nota = float(getattr(j, 'promedio_nota', 0.0) or 0.0)
    barras = _barras(j) + [("Nota", round(nota, 1), 10)]
    col = (ancho - 20) // 2
    for i, b in enumerate(barras):
        bx, by = x + i // 5 * (col + 20), y + i % 5 * 22
        _barra(screen, bx, by, col, b, 84 if i > 4 else 66)
        _explicar_barra(b[0], bx, by, col)
    y += 5 * 22 - 4

    contrato, clausula, color_c = textos_contrato(j)
    temporada = (f"{j.partidos_jugados} partidos, {_goles(j)} goles, {getattr(j, 'asistencias', 0)} asistencias" + (f", {j.lujos} lujos" if getattr(j, 'lujos', 0) else "")
                 + (f", {getattr(j, 'porterias_cero', 0)} vallas invictas" if j.posicion == 'POR' else ""))
    rasgo = texto_rasgo(j)
    caracter = " · ".join(t for t in (f"Rasgo: {rasgo}" if rasgo else "", texto_personalidad(j),
                                      "Canterano" if getattr(j, 'canterano', '') else "") if t)
    lineas = ([(f"{contrato}  ·  {clausula}", color_c)] if rect.width >= 540 else [(contrato, color_c), (clausula, 'blanco')])
    try:
        from alpha_football import rebajas as REB
        reb = REB.info_rebaja(j)
        if reb:
            lineas.insert(0, (f"OFERTA −{reb['pct']}%: {dinero_corto(reb['ahora'])} (antes {dinero_corto(reb['antes'])}) · {reb['motivo']}", 'rojo'))
    except Exception as e_reb:
        logger.debug(f"ficha_jugador: sin rebaja en tarjeta: {e_reb}")
    if nivel == 'imparable':
        lineas.append((f"Forma: {FO.texto_forma(j).lower()} partidos", 'dorado'))
    lineas += [(temporada, 'blanco'), (caracter, 'azul')] + list(extra)
    pygame.draw.line(screen, M.TINTA, (x, y), (rect.right - 15, y), 1)
    y += 6
    for t, color in lineas:
        if y + 20 > tope:
            break
        d = M.texto(screen, t, (x, y), 16, 'negrita' if color in ('rojo', 'dorado') else 'texto',
                    M.ROJO if color == 'rojo' else M.GRIS if color == 'azul' else M.TINTA, ancho=ancho)
        if t.startswith("Rasgo:"):
            EXP.registrar(d, 'rasgo')
        y += 20
    return y


_recuadro = None                         # (casilla, clave, fila) de la señalada en este cuadro
_marco = pygame.Rect(0, 0, 0, 0)          # la ficha del último cuadro
_raton_al_abrir = None                    # dónde estaba el ratón al abrirla: hasta que se mueva, no señala nada
_estatus_de = (None, 0, None)             # (jugador, cuándo, su fila): se rehace cada segundo


def _estatus(j, equipo) -> Optional[dict]:
    """Su fama, su cariño y sus camisetas; sin club, solo la fama."""
    global _estatus_de
    ahora = pygame.time.get_ticks()
    if _estatus_de[0] is j and ahora - _estatus_de[1] < 1000:
        return _estatus_de[2]
    try:
        from alpha_football import estatus as ES
        estado = _estado_activo()
        fila = next((f for f in ES.del_club(estado, equipo) if f['j'] is j), None) if equipo is not None else None
        fila = dict(fila or {'fama': ES.fama(j, None, estado)}, consejos=ES.consejos(j, equipo, estado), historia=ES.historia(j))
        if 'carino' in fila:
            filas = ES.del_club(estado, equipo)
            fila['puesto'] = next(i for i, f in enumerate(filas) if f['j'] is j) + 1
            fila['total'] = sum(f['camisetas'] for f in filas)
    except Exception as e:
        logger.error(f"No se pudo sacar el estatus de {getattr(j, 'apellido', '?')}: {e}")
        fila = None
    _estatus_de = (j, ahora, fila)
    return fila


def _dibujar_estatus(screen, x: int, y: int, ancho: int, j, equipo) -> int:
    """Tres casillas: lo famoso que es, cuánto lo quieren y las camisetas que vende."""
    global _recuadro, _raton_al_abrir
    from alpha_football import estatus as ES
    _recuadro = None
    raton = pygame.mouse.get_pos()
    f = _estatus(j, equipo)
    if f is None:
        return y
    casillas = [(ES.texto_fama(f['fama'], f['historia']), f"Fama {f['fama']}", 'fama')]
    if 'carino' in f:
        casillas += [(ES.texto_carino(f['carino']), f"Cariño {f['carino']}", 'carino'),
                     (f"{f['camisetas']:,}".replace(',', '.'), "Camisetas al año", 'camisetas_jugador')]
    w = (ancho - 6 * (len(casillas) - 1)) // len(casillas)
    rects = [pygame.Rect(x + i * (w + 6), y, w, 52) for i in range(len(casillas))]
    if not any(b['rect'] == rects[0] for b in navegacion.blancos()):       # se acaba de abrir
        _raton_al_abrir = raton
    elif raton != _raton_al_abrir:
        _raton_al_abrir = None
    for r, (v, t, clave) in zip(rects, casillas):
        navegacion.registrar(r, t, informa=True)
        elegida = (_raton_al_abrir is None and r.collidepoint(raton)) or navegacion.tiene_foco(r)
        _casilla(screen, r, v, t, elegida, px=24)
        if elegida:
            _recuadro = (r, clave, f)
    return y + 62


def dibujar_recuadro(screen) -> None:
    """Arriba a la derecha de la ficha: qué significa la casilla señalada y qué puede hacer el jugador para subirla."""
    global _recuadro
    if _recuadro is None:
        return
    from alpha_football import estatus as ES
    (_, clave, f), _recuadro = _recuadro, None
    if clave == 'camisetas_jugador':
        titulo, ideas = f"{f['puesto']}.º que más vende en su club", []
        parte = round(100 * f['camisetas'] / max(1, f['total']))
        texto = f"De cada 100 camisetas del club, {parte} llevan su nombre. Las venden la fama y el cariño: sube cualquiera de los dos y vende más."
    else:
        ideas = f['consejos']['fama' if clave == 'fama' else 'carino'][:4]
        if clave == 'fama':
            titulo, texto = "Para ser más conocido", "Lo famoso que es en el mundo, de 0 a 100."
            if f['historia'] >= ES.LEYENDA:
                titulo, texto, ideas = "Ya es historia", "Lo que hizo en su carrera no se borra: su fama no baja aunque baje su nivel.", []
        else:
            titulo, texto = "Para que lo quieran más", "Cuánto lo quiere la hinchada de su club, de 0 a 100."
    barra = clave == 'fama' and 0 < f['historia'] < ES.LEYENDA
    ancho = 328
    ls = M.lineas(texto, ancho, 16)
    alto = 42 + 20 * len(ls) + 24 * len(ideas) + (8 if ideas else 0) + (52 if barra else 0) + 10
    r = pygame.Rect(0, 0, ancho + 28, alto)
    r.topright = (_marco.right - 18, _marco.y + 62)
    r.clamp_ip((8, 8, 1264, 686))
    pygame.draw.rect(screen, M.PAPEL, r.inflate(8, 8))
    pygame.draw.rect(screen, M.TINTA, r)
    M.texto(screen, titulo, (r.x + 14, r.y + 21), 24, 'titulo', M.PAPEL, 'midleft', ancho)
    y = r.y + 37
    for ln in ls:
        M.texto(screen, ln, (r.x + 14, y), 16, color=M.GRIS_CLARO)
        y += 20
    y += 8 if ideas else 0
    for t, n in ideas:
        M.texto(screen, t[0].upper() + t[1:], (r.x + 14, y + 12), 17, 'negrita', M.PAPEL, 'midleft', ancho - 44)
        M.texto(screen, f"+{n}", (r.right - 14, y + 12), 21, 'titulo', M.PAPEL, 'midright')
        y += 24
    if barra:
        M.texto(screen, "Camino a leyenda mundial", (r.x + 14, y + 16), 16, 'negrita', M.PAPEL, 'midleft')
        M.texto(screen, f"{f['historia']:.0f} de {ES.LEYENDA}", (r.right - 14, y + 16), 16, 'negrita', M.PAPEL, 'midright')
        M.barra(screen, (r.x + 14, y + 30, ancho, 10), f['historia'] / ES.LEYENDA, 1.0, M.PAPEL, (80, 80, 80))


def _titulo(screen, t: str, x: int, y: int, ancho: int) -> int:
    M.texto(screen, t, (x, y + 14), 28, 'titulo', ancla='midleft', ancho=ancho)
    pygame.draw.line(screen, M.TINTA, (x, y + 31), (x + ancho - 1, y + 31), 2)
    return y + 40


def _grande(screen, rect, j, estado_txt, extra, equipo, club, libre, hueco_cab: int = 0) -> int:
    from alpha_football import forma as FO
    from alpha_football.negociacion import dinero_exacto
    M.vineta(screen, rect)
    cab = pygame.Rect(rect.x, rect.y, rect.width, 52)
    pygame.draw.rect(screen, M.TINTA, cab)
    lesion = _texto_lesion_ficha(j)
    aviso = lesion or estado_txt
    fin = cab.right - 18 - hueco_cab
    if aviso:
        w = min(440, M.fuente(18, 'negrita').size(aviso)[0] + 24)
        r = pygame.Rect(fin - w, cab.y + 11, w, 30)
        pygame.draw.rect(screen, M.ROJO if lesion else M.PAPEL, r)
        M.texto(screen, aviso, r.center, 18, 'negrita', M.PAPEL if lesion else M.TINTA, 'center', w - 16)
        fin = r.x - 16
    d = M.texto(screen, f"{j.nombre} {j.apellido}", (cab.x + 18, cab.centery + 1), 36, 'titulo', M.PAPEL, 'midleft', min(520, fin - cab.x - 34 - 200), 20)
    puesto = PS.puesto_de(j)
    datos = ", ".join(t for t in (PS.PUESTOS[puesto][0], f"{j.edad} años", getattr(j, 'nacionalidad', ''),
                                  getattr(equipo, 'nombre', None) or (club if isinstance(club, str) else '')) if t)
    libre_cab = fin - d.right - 16
    ls, px = [datos], 18
    if M.fuente(18).size(datos)[0] > libre_cab:                  # no cabe en una línea: en dos, enteros
        ls, px = M.lineas_que_caben(datos, libre_cab, 17, 'texto', 2, 13)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (d.right + 16, cab.centery + 1 + (i * 2 - len(ls) + 1) * 10), px, color=M.GRIS_CLARO, ancla='midleft', ancho=libre_cab)
    y0, fondo = cab.bottom + 14, rect.bottom - 14 - libre

    # quién es: dibujo, dorsal y los cuatro números que importan
    a = pygame.Rect(rect.x + 18, y0, 290, fondo - y0 - 164)
    _retrato(screen, a, j, equipo, club)
    dorsal = dorsal_de(j, equipo)
    if dorsal:
        r = pygame.Rect(a.x, a.y, 34 + 34 * len(dorsal), 72)
        pygame.draw.rect(screen, M.TINTA, r)
        M.texto(screen, dorsal, (r.centerx, r.centery + 2), 70, 'titulo', M.PAPEL, 'center')
    if es_capitan(j, equipo):
        EXP.registrar(M.etiqueta(screen, "Capitán", (a.right - 6, a.y + 6), 18, M.ROJO, 'topright'), 'capitan')
    nivel = FO.nivel(j)
    quedan = FO.partidos_restantes(j)
    casillas = ((j.overall, "Media"), (pot_texto(j), "Potencial"),
                (FO.TEXTO[nivel].capitalize(), f"Forma, le quedan {quedan}" if quedan else "Forma"),
                (dinero_corto(_valor(j)), "Valor"))
    for i, (v, t) in enumerate(casillas):
        caja = pygame.Rect(a.x + i % 2 * 148, a.bottom + 10 + i // 2 * 78, 142, 70)
        _casilla(screen, caja, v, t, i == 0, 46 if i < 2 else 34)
        if i < 3:
            EXP.registrar(caja, ('media', 'potencial', 'forma')[i])
        if i == 2:
            FF.poner(screen, j, (caja.right - 17, caja.bottom - 17), 22)

    # qué sabe hacer y cómo le va
    x, ancho = a.right + 26, 440
    y = _titulo(screen, "Atributos", x, y0, ancho)
    for b in _barras(j):
        _barra(screen, x, y + 8, ancho, b, 104, 18, 13)
        _explicar_barra(b[0], x, y + 8, ancho)
        y += 23
    y = _titulo(screen, "Temporada", x, y + 6, ancho)
    nota = float(getattr(j, 'promedio_nota', 0.0) or 0.0)
    marcas = [(j.partidos_jugados, "Partidos"), (_goles(j), "Goles"), (getattr(j, 'asistencias', 0), "Asistencias"),
              (f"{nota:.1f}" if j.partidos_jugados else "—", "Nota")]
    if getattr(j, 'lujos', 0):
        marcas.insert(3, (j.lujos, "Lujos"))
    if j.posicion == 'POR':
        marcas.append((getattr(j, 'porterias_cero', 0), "Invictas"))
    w = (ancho - 6 * (len(marcas) - 1)) // len(marcas)
    for i, (v, t) in enumerate(marcas):
        _casilla(screen, pygame.Rect(x + i * (w + 6), y, w, 56), v, t, px=30)
    y = _dibujar_estatus(screen, x, y + 62, ancho, j, equipo)
    rasgo = texto_rasgo(j)
    filas = [("Rasgo", f"{rasgo}: {EFECTO_RASGO[j.rasgo]}" if j.rasgo in EFECTO_RASGO else rasgo or "Ninguno. Todavía."),
             ("Carácter", texto_personalidad(j) + (", canterano" if getattr(j, 'canterano', '') else ""))]
    en_marcha = PS.rodaje(j)
    if en_marcha:
        filas.append(("Adaptación", ", ".join(f"{p} {v:.0f} de {meta} partidos" for p, v, meta in en_marcha[:2])))
    reb = None
    try:
        from alpha_football import rebajas as REB
        reb = REB.info_rebaja(j)
        if reb:
            filas.insert(0, ("Rebaja", f"−{reb['pct']}% · {reb['motivo']}"))
    except Exception as e_reb:
        logger.debug(f"ficha_jugador: sin rebaja en ficha grande: {e_reb}")
    filas += [tuple(str(t).split(': ', 1)) if ': ' in str(t) else ("", t) for t, _c in extra]
    for nombre, t in filas:
        if y + 20 > fondo:
            break
        M.texto(screen, nombre, (x, y), 17, 'negrita')
        d = M.texto(screen, t, (x + (84 if nombre else 0), y), 17, ancho=ancho - 84)
        if nombre == "Rasgo":
            EXP.registrar((x, y, d.right - x, d.height), 'rasgo')
        y += 22

    # dónde rinde y cuánto cuesta
    x, ancho = x + ancho + 26, rect.right - 18 - (x + ancho + 26)
    y = _titulo(screen, "Dónde rinde", x, y0, ancho)
    r = pygame.Rect(x, y, ancho, fondo - y - 28 - 40 - 4 * 23)
    canchita(screen, r, j)
    EXP.registrar(r, 'puesto')
    _leyenda(screen, x, r.bottom + 15, ancho)
    y = _titulo(screen, "Contrato", x, r.bottom + 28, ancho)
    anios = int(getattr(j, 'contrato_anios', 0) or 0)
    sueldo = int(getattr(j, 'salario', 0) or 0)
    con = anios > 0 or sueldo > 0
    for nombre, v, malo in (("Le quedan", f"{anios} año{'s' if anios != 1 else ''}" if con else "Sin contrato", con and anios <= 1),
                            ("Sueldo al año", dinero_exacto(sueldo) if con else "—", False),
                            ("Cláusula", dinero_exacto(getattr(j, 'clausula', 0)) if con else "—", False),
                            ("Valor", dinero_exacto(_valor(j)), False)):
        if nombre == "Valor" and reb:
            M.texto(screen, f"Oferta (−{reb['pct']}%)", (x, y), 17, 'negrita', M.ROJO)
            r_new = M.texto(screen, dinero_corto(reb['ahora']), (x + ancho, y), 17, 'negrita', M.ROJO, 'topright')
            r_old = M.texto(screen, dinero_corto(reb['antes']), (r_new.x - 8, y), 15, 'texto', M.GRIS, 'topright')
            pygame.draw.line(screen, M.ROJO, (r_old.x - 1, r_old.centery), (r_old.right + 1, r_old.centery), 2)
        else:
            M.texto(screen, nombre, (x, y), 17)
            M.texto(screen, v, (x + ancho, y), 17, 'negrita', M.ROJO if malo else M.TINTA, 'topright')
        y += 23
    return fondo


# ════════════════════════════════════════════════════════════ la ficha grande como ventana

def rects_acciones(n: int, rect: pygame.Rect = R_GRANDE) -> list:
    """Los `n` botones del pie de la ficha grande."""
    w = (rect.width - 36 - 10 * (n - 1)) // max(1, n)
    return [pygame.Rect(rect.x + 18 + i * (w + 10), rect.bottom - 14 - ALTO_BOTON, w, ALTO_BOTON) for i in range(n)]


def dibujar_ventana(screen, j, acciones: list, mouse_pos, estado_txt: str = "", extra: Optional[list] = None,
                    club=None) -> None:
    """La ficha grande encima de la pantalla. `acciones`: [(clave, texto, tecla)]; la primera es la principal."""
    navegacion.modal()
    M.velo(screen)
    dibujar_ficha(screen, R_GRANDE, j, estado_txt, extra, club, ALTO_BOTON + 12, 2 * R_COMPARAR.width + 20)
    from alpha_football.ui import comparar
    comparar.hay_ficha(j)
    M.boton(screen, R_HINCHADA, "HINCHADA (Z)", R_HINCHADA.collidepoint(mouse_pos), px=17)
    M.boton(screen, R_COMPARAR, "COMPARAR (X)", R_COMPARAR.collidepoint(mouse_pos), px=17)
    for i, ((_c, t, _k), r) in enumerate(zip(acciones, rects_acciones(len(acciones)))):
        M.boton(screen, r, t, r.collidepoint(mouse_pos), principal=i == 0 and len(acciones) > 1, px=18)
    dibujar_recuadro(screen)


def accion_ventana(acciones: list, teclas: list, click) -> Optional[str]:
    """La clave de la acción pulsada con la ficha grande abierta ('cerrar' con Esc o un clic fuera)."""
    for k in teclas:
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return 'cerrar'
        for clave, _t, tecla in acciones:
            if tecla is not None and k == tecla:
                return clave
    if click:
        for (clave, _t, _k), r in zip(acciones, rects_acciones(len(acciones))):
            if r.collidepoint(click):
                return clave
        if not R_GRANDE.collidepoint(click):
            return 'cerrar'
    return None


# --- v0.4.27.0: favoritos desde cualquier ficha de un jugador ajeno ----------------------------------------------
# Usa el sistema de siempre (negociacion.es_favorito / alternar_favorito: por nombre completo en
# datos_carrera['favoritos'], sin tope). Lo comparten NOTICIAS, el ojeador y la negociación; el buscador y
# FAVORITOS ya tenían su botón. La tecla es F en todas.

TECLA_FAVORITO = pygame.K_f


def puede_ser_favorito(estado: dict, j) -> bool:
    """Solo se sigue a un jugador de otro club o libre: los de tu plantilla no (favoritos() los excluye)."""
    try:
        mi = estado.get('mi_equipo')
        nombre = getattr(j, 'nombre_completo', None)
        if mi is None or j is None or not nombre:
            return False
        return nombre not in {x.nombre_completo for x in getattr(mi, 'jugadores', []) or []}
    except Exception as e:
        logger.error(f"No se pudo comprobar si es un posible favorito: {e}")
        return False


def dibujar_boton_favorito(screen, rect: pygame.Rect, estado: dict, j, mouse_pos) -> None:
    """Botón AGREGAR A FAVORITOS / QUITAR DE FAVORITOS (con su estrella, como en el buscador). No dibuja nada si
    el jugador es de tu plantilla."""
    if not puede_ser_favorito(estado, j):
        return
    try:
        from alpha_football import negociacion as N
        from alpha_football.ui.buscador_screen import dibujar_boton_favorito as _boton
        _boton(screen, rect, N.es_favorito(estado, j), mouse_pos)
    except Exception as e:
        logger.error(f"No se pudo dibujar el botón de favoritos: {e}")


def alternar_favorito(estado: dict, j) -> Optional[str]:
    """Agrega o quita a `j` de favoritos (sin duplicar) y devuelve el aviso para mostrar; None si no se puede."""
    if not puede_ser_favorito(estado, j):
        return None
    try:
        from alpha_football import negociacion as N
        queda = N.alternar_favorito(estado, j)
        return f"{j.nombre_completo} {'agregado a' if queda else 'quitado de'} favoritos"
    except Exception as e:
        logger.error(f"No se pudo cambiar el favorito: {e}")
        return None
