# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Negociación (Pygame)
v2.9.0: fichar ya no es directo. 1) oferta al club (acepta, rechaza con contraoferta o
se paga la cláusula); 2) contrato con el jugador (salario anual, años y cláusula).
Las renovaciones usan solo el paso 2. Estado en estado['neg'] (negociacion.iniciar_negociacion).
"""
from __future__ import annotations

from alpha_football.ui import manga as M, mercado_comun as MC, navegacion
import logging
from typing import Optional
import pygame

try:
    from alpha_football.ui.theme import (
        SCREEN_W, SCREEN_H, COLORS, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
    )
except Exception:
    SCREEN_W, SCREEN_H = 1280, 720
    COLORS = {'bg': (10, 14, 26), 'verde': (0, 255, 136), 'dorado': (255, 215, 0),
              'rojo': (255, 68, 68), 'azul': (0, 191, 255), 'blanco': (255, 255, 255), 'panel': (20, 26, 46)}
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
    def draw_button(screen, rect, text, hover): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=6); return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

from alpha_football import negociacion as N
from alpha_football import finanzas as F
from alpha_football.ui.entrada_monto import editar_valor   # v3.5.0
from alpha_football.posiciones import texto_puestos  # noqa: E402
from alpha_football.cantera_vida import pot_texto  # noqa: E402

logger = logging.getLogger(__name__)

R_INFO = pygame.Rect(24, 104, 360, 592)         # v3.9.0: termina en y=696 (antes 704, bajo la barra)
R_CLUB = pygame.Rect(396, 104, 860, 288)        # la conversación
R_JUG = pygame.Rect(396, 402, 860, 294)         # la mesa: lo que propones
MAX_CHARLA = 12
CLAUSULAS = [1.5, 2.0, 3.0]


def _orden_foco(etapa: str, modo: str = '') -> list:
    """v4.2.0: botones que recorre el teclado en cada etapa (el primero tiene el foco al entrar)."""
    if modo == 'prestamo' and etapa == 'jugador':      # préstamo: mismo contrato, solo PROPONER
        return ['proponer', 'volver', 'favorito']
    return {'club': ['ofertar', 'clausula', 'monto_menos', 'monto_mas', 'volver', 'favorito'],
            'jugador': ['proponer', 'sal_menos', 'sal_mas', 'anios_menos', 'anios_mas', 'clau_ciclo', 'volver', 'favorito'],
            }.get(etapa, ['volver'])


def _rects() -> dict:
    x, y = R_JUG.x + 20, R_JUG.y
    return {
        # paso 1: el club
        'monto_menos': pygame.Rect(x, y + 84, 170, 52),
        'monto_mas': pygame.Rect(x + 540, y + 84, 170, 52),
        'ofertar': pygame.Rect(x, y + 214, 300, 58),
        'clausula': pygame.Rect(x + 320, y + 214, 500, 58),    # v3.5.0: cabe el monto exacto
        # paso 2: el jugador
        'sal_menos': pygame.Rect(x, y + 84, 108, 52),
        'sal_mas': pygame.Rect(x + 372, y + 84, 108, 52),
        'anios_menos': pygame.Rect(x + 540, y + 84, 70, 52),
        'anios_mas': pygame.Rect(x + 750, y + 84, 70, 52),
        'clau_ciclo': pygame.Rect(x, y + 148, 480, 48),
        'proponer': pygame.Rect(x, y + 214, 480, 58),
        'volver': pygame.Rect(M.R_VOLVER),                  # en el encabezado (VOLVER / CANCELAR)
        'favorito': pygame.Rect(R_INFO.x + 20, R_INFO.bottom - 62, R_INFO.width - 40, 48),   # v0.4.27.0 (tecla F)
        'monto': pygame.Rect(x + 180, y + 84, 350, 52),          # v3.9.0: cajas expuestas (ayuda H)
        'salario': pygame.Rect(x + 116, y + 84, 248, 52),
        'anios': pygame.Rect(x + 618, y + 84, 124, 52),
    }


def _m(v) -> str:
    return N.dinero_exacto(v)          # v3.5.0: montos exactos


def _favorito(estado: dict, neg: dict, j) -> None:
    """v0.4.27.0: agrega o quita al jugador de favoritos (el mismo sistema del buscador; los de tu plantilla no)."""
    from alpha_football.ui.ficha_jugador import alternar_favorito
    texto = alternar_favorito(estado, j)
    if texto:
        neg['msg_fav'] = (texto, pygame.time.get_ticks() + 3000)


def _caja(screen, rect, texto, color='blanco'):
    pygame.draw.rect(screen, M.TINTA if color == 'verde' else M.TONO, rect)
    pygame.draw.rect(screen, M.TINTA, rect, 2)
    M.texto(screen, texto, rect.center, 34, 'titulo', M.PAPEL if color == 'verde' else M.TINTA, 'center', rect.width - 12)


def _decir(neg: dict, quien: str, texto: str, malo: bool = False) -> None:
    """Una frase más en la conversación ('tu', 'ellos' o 'aviso')."""
    charla = neg.setdefault('charla', [])
    charla.append((quien, texto, malo))
    del charla[:-MAX_CHARLA]


def _anotar_respuesta(neg: dict) -> None:
    """Cada mensaje nuevo de la negociación pasa a la conversación como respuesta."""
    msg = neg.get('msg')
    if msg and msg is not neg.get('_msg_visto'):
        neg['_msg_visto'] = msg
        _decir(neg, 'ellos', str(msg[0]), msg[1] == 'rojo')


def _saludo(neg: dict) -> str:
    j, club, modo = neg['jugador'], neg['club'], neg['modo']
    if modo == 'renovar':
        return f"{j.nombre_completo}: «Hablemos de mi sueldo. Sin lloriqueos»."
    if club is None:
        return f"{j.nombre_completo}: «Estoy libre, pero no regalado»."
    return f"{club.nombre}: «Te escucho. Tengo asado a las dos»."


def _dibujar_charla(screen, estado: dict, neg: dict) -> None:
    """La conversación: lo tuyo a la derecha en tinta, lo suyo a la izquierda en papel; lo último, abajo."""
    M.vineta(screen, R_CLUB)
    intentos = sum(1 for q, _t, _m in neg.get('charla', []) if q == 'tu')
    y0 = M.titulo_bloque(screen, R_CLUB, "La conversación",
                         f"Propuestas: {intentos}. Puedes insistir sin límite", 40)
    y = R_CLUB.bottom - 10
    frases = [('ellos', _saludo(neg), False)] + list(neg.get('charla', []))
    for quien, texto, malo in reversed(frases):
        lineas, px = M.lineas_que_caben(texto, 560, 19, 'negrita', 2, 15)
        ancho = max(M.fuente(px, 'negrita').size(t)[0] for t in lineas) + 32
        alto = 14 + len(lineas) * 22
        if y - alto < y0 + 6:
            break
        tuyo = quien == 'tu'
        r = pygame.Rect(0, y - alto, ancho, alto)
        r.x = R_CLUB.right - 16 - ancho if tuyo else R_CLUB.x + 16
        pygame.draw.rect(screen, M.TINTA if tuyo else M.PAPEL if malo else M.TONO, r)
        pygame.draw.rect(screen, M.ROJO if malo else M.TINTA, r, 3 if malo else 2)
        for k, t in enumerate(lineas):
            M.texto(screen, t, (r.x + 16, r.y + 18 + k * 22), px, 'negrita', M.PAPEL if tuyo else M.TINTA, 'midleft')
        y = r.y - 7


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna la pantalla de origen al terminar/cancelar, o None para seguir aquí."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        neg = estado.get('neg')
        if neg is not None and not neg.get('_foco_listo'):   # v4.2.0: cada negociación arranca en OFERTAR
            for k in ('foco_neg_club', 'foco_neg_jugador', 'foco_neg_hecho'):
                estado.pop(k, None)
            neg['_foco_listo'] = True
        mi = estado.get('mi_equipo')
        if not neg or mi is None:
            return 'league_screen'
        j, club, modo = neg['jugador'], neg['club'], neg['modo']
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        precio = N.precio_fichaje(j)
        paso_monto = max(10_000, int(precio * 0.05))
        pedido_ref = N.salario_pedido(j, modo, neg['clausula_mult'])
        paso_sal = max(5_000, int(pedido_ref * 0.05))

        def salir():
            destino = neg.get('volver', 'league_screen')
            estado.pop('neg', None)
            return destino

        # v4.2.0: ← → / Tab recorren los botones de la etapa, Enter los pulsa (los dígitos siguen al monto)
        from alpha_football.ui.foco import traducir_eventos, marcar
        orden_foco = _orden_foco(neg['etapa'], modo)
        _foco, eventos = traducir_eventos(estado, f"foco_neg_{neg['etapa']}", [rects[k] for k in orden_foco],
                                          list(pygame.event.get()))
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                return salir()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_f:      # v0.4.27.0: F = agregar / quitar de favoritos
                _favorito(estado, neg, j)
                continue
            if ev.type == pygame.KEYDOWN and neg['etapa'] == 'club' and modo != 'prestamo':   # v3.5.0: monto tecleable (el % no)
                neg['monto'] = editar_valor(neg['monto'], ev)
                continue
            if ev.type != pygame.MOUSEBUTTONDOWN or ev.button != 1:
                continue
            p = ev.pos
            if rects['volver'].collidepoint(p):
                return salir()
            if rects['favorito'].collidepoint(p):                       # v0.4.27.0
                _favorito(estado, neg, j)
                continue
            if neg['etapa'] == 'club':
                if modo == 'prestamo':      # préstamo: % del sueldo que pagas y duración
                    from alpha_football import prestamos as PR
                    if rects['monto_menos'].collidepoint(p):
                        neg['pct'] = max(PR.PCT_PASO, neg['pct'] - PR.PCT_PASO)
                    elif rects['monto_mas'].collidepoint(p):
                        neg['pct'] = min(100, neg['pct'] + PR.PCT_PASO)
                    elif rects['clausula'].collidepoint(p):
                        neg['meses'] = 12 if neg['meses'] == 6 else 6
                    elif rects['ofertar'].collidepoint(p):
                        _decir(neg, 'tu', f"Préstamo de {neg['meses']} meses y pago el {neg['pct']}% del sueldo.")
                        resp, msg = PR.evaluar_pedido(estado, j, club, neg['meses'], neg['pct'])
                        neg['msg'] = (msg, {'acepta': 'verde', 'analiza': 'azul'}.get(resp, 'rojo'))
                        if resp == 'acepta':
                            neg['etapa'] = 'jugador'
                        elif resp == 'analiza':
                            neg['etapa'], neg['acuerdo_club'] = 'hecho', False
                    continue
                if rects['monto_menos'].collidepoint(p):
                    neg['monto'] = max(0, neg['monto'] - paso_monto)
                elif rects['monto_mas'].collidepoint(p):
                    neg['monto'] += paso_monto
                elif rects['ofertar'].collidepoint(p) or rects['clausula'].collidepoint(p):
                    if rects['clausula'].collidepoint(p):
                        neg['monto'] = int(j.clausula)
                    _decir(neg, 'tu', f"Te doy {_m(neg['monto'])}.")
                    if neg['monto'] > mi.balance:
                        neg['msg'] = ("No te alcanza el presupuesto para esa oferta.", 'rojo')
                        continue
                    # v3.5.0: acepta / "lo analizamos" (respuesta por correo) / rechaza
                    resp, msg, contra = N.evaluar_compra(estado, j, club, neg['monto'])
                    if resp == 'acepta':
                        neg['msg'] = (msg, 'verde')
                        neg['etapa'] = 'jugador'
                    elif resp == 'analiza':
                        neg['msg'] = (msg, 'azul')
                        neg['etapa'], neg['acuerdo_club'] = 'hecho', False
                    else:
                        neg['msg'] = (msg, 'rojo')
                        if contra:
                            neg['contra_club'] = contra
            elif neg['etapa'] == 'jugador':
                if modo == 'prestamo':      # préstamo: el jugador acepta o no (mismo contrato)
                    if rects['proponer'].collidepoint(p):
                        _decir(neg, 'tu', f"Vente a préstamo {neg['meses']} meses.")
                        from alpha_football import prestamos as PR
                        ok_j, msg_j = PR.acepta_jugador(estado, j, club)
                        if not ok_j:
                            neg['msg'], neg['etapa'], neg['acuerdo_jugador'] = (msg_j, 'rojo'), 'hecho', False
                            continue
                        ok, msg = PR.cerrar_pedido(estado, j, club, neg['meses'], neg['pct'])
                        neg['msg'] = (msg, 'verde' if ok else 'rojo')
                        neg['etapa'] = 'hecho'
                        estado.pop('busq_resultados', None)
                    continue
                if rects['sal_menos'].collidepoint(p):
                    neg['salario'] = max(F.SALARIO_MIN, neg['salario'] - paso_sal)
                elif rects['sal_mas'].collidepoint(p):
                    neg['salario'] += paso_sal
                elif rects['anios_menos'].collidepoint(p):
                    neg['anios'] = max(1, neg['anios'] - 1)
                elif rects['anios_mas'].collidepoint(p):
                    neg['anios'] = min(5, neg['anios'] + 1)
                elif rects['clau_ciclo'].collidepoint(p):
                    i = CLAUSULAS.index(neg['clausula_mult']) if neg['clausula_mult'] in CLAUSULAS else 1
                    neg['clausula_mult'] = CLAUSULAS[(i + 1) % len(CLAUSULAS)]
                elif rects['proponer'].collidepoint(p):
                    _decir(neg, 'tu', f"{_m(neg['salario'])} al año, {neg['anios']} año{'s' if neg['anios'] != 1 else ''}, "
                                      f"cláusula ×{neg['clausula_mult']:g}.")
                    ok, msg, contra = N.evaluar_contrato(j, neg['salario'], neg['anios'], neg['clausula_mult'], modo)
                    if not ok:
                        aviso = N.analizar_contrato(estado, neg)     # v4.4.0: "lo analizo" si está cerca
                        if aviso:
                            neg['msg'] = (aviso, 'azul')
                            neg['etapa'], neg['acuerdo_jugador'] = 'hecho', False
                        else:
                            neg['msg'] = (msg, 'rojo')
                        continue
                    if modo == 'renovar':
                        N.renovar(estado, j, neg['salario'], neg['anios'], neg['clausula_mult'])
                        neg['msg'], neg['etapa'] = (f"¡{j.nombre_completo} renovó por {neg['anios']} años!", 'verde'), 'hecho'
                    else:
                        ok, msg = N.completar_fichaje(estado, j, club, neg['monto'], neg['salario'],
                                                      neg['anios'], neg['clausula_mult'])
                        neg['msg'] = (msg, 'verde' if ok else 'rojo')
                        if ok:
                            neg['etapa'] = 'hecho'
                            estado.pop('busq_resultados', None)

        # --- Dibujo ---
        _anotar_respuesta(neg)
        draw_gradient_bg(screen)
        titulo = {"renovar": "Renovación", "prestamo": "Préstamo"}.get(modo, "Negociación")
        M.cabecera(screen, titulo, mouse_pos,
                   f"{j.nombre_completo}  ·  Masa salarial {_m(F.masa_salarial(mi, estado))}/año", mi, None,
                   rects['volver'].x - 12)
        cancelar = rects['volver']
        M.boton(screen, cancelar, "VOLVER" if neg['etapa'] == 'hecho' else "CANCELAR", cancelar.collidepoint(mouse_pos))
        MC.franja_estado(screen, estado)

        M.vineta(screen, R_INFO)
        M.titulo_bloque(screen, R_INFO, j.nombre_completo, texto_puestos(j), 44)
        x, ancho = R_INFO.x + 18, R_INFO.width - 36
        dueno = club or (mi if modo == 'renovar' else None)
        foto = pygame.Rect(x, R_INFO.y + 54, 140, 164)
        MC.figura(screen, foto, estado, j, dueno)
        x1, w1 = foto.right + 14, R_INFO.right - 18 - foto.right - 14
        M.insignia(screen, dueno, (x1 + 20, foto.y + 26), 46)
        nombres, px = M.lineas_que_caben(getattr(dueno, 'nombre', 'Agente libre'), w1, 19, 'negrita', 2, 14)
        for k, t in enumerate(nombres):
            M.texto(screen, t, (x1, foto.y + 60 + k * 18), px, 'negrita', ancla='midleft', ancho=w1)
        M.texto(screen, f"{j.edad} años", (x1, foto.y + 100), 18, 'texto', M.GRIS, 'midleft', w1)
        M.texto(screen, getattr(j, 'nacionalidad', '') or "", (x1, foto.y + 122), 17, 'texto', M.GRIS, 'midleft', w1)
        M.texto(screen, f"Media {j.overall}", (x1, foto.y + 148), 28, 'titulo', ancla='midleft', ancho=w1)
        y = foto.bottom + 14
        if modo != 'renovar':
            comparado = MC.comparacion(estado, j)[0]
            M.texto(screen, comparado, (x, y), 19, 'negrita', ancla='midleft', ancho=ancho)
        M.texto(screen, f"Techo {pot_texto(j)}", (x, y + 24), 17, ancla='midleft')

        def dato(rotulo, valor, y):
            M.texto(screen, rotulo, (x, y), 17, 'texto', M.GRIS, 'midleft', 130)
            M.texto(screen, valor, (x + ancho, y), 19, 'negrita', ancla='midright', ancho=ancho - 135)
            pygame.draw.line(screen, M.TONO, (x, y + 13), (x + ancho, y + 13), 2)
        y += 54
        dato("Valor", _m(F._valor(j)), y)
        dato("Precio", _m(precio), y + 28)
        dato("Sueldo actual", f"{_m(j.salario)} / año", y + 56)
        dato("Le queda", f"{j.contrato_anios} año{'s' if j.contrato_anios != 1 else ''}", y + 84)
        dato("Cláusula", _m(j.clausula), y + 112)
        # v0.4.27.0: AGREGAR A / QUITAR DE FAVORITOS (solo si el jugador no es de tu plantilla)
        from alpha_football.ui.ficha_jugador import dibujar_boton_favorito, puede_ser_favorito
        dibujar_boton_favorito(screen, rects['favorito'], estado, j, mouse_pos)
        aviso_fav = neg.get('msg_fav')
        if aviso_fav and pygame.time.get_ticks() < aviso_fav[1]:
            M.texto(screen, aviso_fav[0], (x, rects['favorito'].y - 14), 15, 'negrita', ancla='midleft', ancho=ancho)
        elif puede_ser_favorito(estado, j):
            M.texto(screen, "Tecla F: favorito", (x, rects['favorito'].y - 14), 14, 'texto', M.GRIS, 'midleft')

        _dibujar_charla(screen, estado, neg)

        mx, my = R_JUG.x + 20, R_JUG.y

        def linea(t, pos, px=18, estilo='texto', color=M.GRIS, w=None):
            M.texto(screen, t, pos, px, estilo, color, 'midleft', w or R_JUG.right - 20 - pos[0])

        def paso(t, derecha):
            M.vineta(screen, R_JUG)
            M.titulo_bloque(screen, R_JUG, t, derecha, 40)

        def pasos(menos, mas, cuanto):
            draw_button(screen, rects[menos], f"− {cuanto}", rects[menos].collidepoint(mouse_pos))
            draw_button(screen, rects[mas], f"+ {cuanto}", rects[mas].collidepoint(mouse_pos))

        etapa = neg['etapa']
        if etapa == 'club' and modo == 'prestamo':
            # préstamo: % del sueldo que pagas (de 10 en 10) y duración 6 meses / 1 año
            from alpha_football import prestamos as PR
            paso(f"Paso 1 de 2: préstamo de {club.nombre}", "Tu turno")
            linea("Qué parte de su sueldo pagas tú", (mx, my + 62))
            _caja(screen, rects['monto'], f"{neg['pct']}%", 'verde')
            pasos('monto_menos', 'monto_mas', f"{PR.PCT_PASO} puntos")
            linea(f"Sueldo {_m(j.salario)} al año: pones {_m(j.salario * neg['pct'] // 100)}.", (mx, my + 168), 19,
                  'negrita', M.TINTA)
            M.boton(screen, rects['ofertar'], "PEDIR", rects['ofertar'].collidepoint(mouse_pos), principal=True)
            draw_button(screen, rects['clausula'], f"DURACIÓN: {'6 MESES' if neg['meses'] == 6 else '1 AÑO'} (cambiar)",
                        rects['clausula'].collidepoint(mouse_pos))
        elif etapa == 'club':
            paso(f"Paso 1 de 2: oferta a {club.nombre}", "Tu turno")
            linea("Tu oferta (escribe la cifra o sube y baja)", (mx, my + 62))
            _caja(screen, rects['monto'], _m(neg['monto']), 'verde')
            pasos('monto_menos', 'monto_mas', MC.M_dinero(paso_monto))
            extra = f"  ·  Pidieron {_m(neg['contra_club'])}" if neg.get('contra_club') else ""
            linea(f"Precio de mercado {_m(precio)}  ·  Cláusula {_m(j.clausula)}{extra}", (mx, my + 168), 19,
                  'negrita', M.TINTA)
            linea("Cada toque es un 5% del precio.", (mx, my + 192), 16)
            M.boton(screen, rects['ofertar'], "OFERTAR", rects['ofertar'].collidepoint(mouse_pos), principal=True)
            draw_button(screen, rects['clausula'], f"PAGAR CLÁUSULA ({_m(j.clausula)})",
                        rects['clausula'].collidepoint(mouse_pos))
        elif etapa == 'jugador' and modo == 'prestamo':
            # préstamo: sigue con su contrato; solo hay que convencer al jugador
            paso("Paso 2 de 2: convence al jugador", "Tu turno")
            linea(f"Mismo contrato. Duración {'6 meses' if neg['meses'] == 6 else '1 año'}; "
                  f"pagas el {neg['pct']}% del sueldo.", (mx, my + 110), 20, 'negrita', M.TINTA)
            M.boton(screen, rects['proponer'], "PROPONER PRÉSTAMO", rects['proponer'].collidepoint(mouse_pos),
                    principal=True)
        elif etapa == 'jugador':
            paso("Renovación" if modo == 'renovar' else "Paso 2 de 2: contrato con el jugador", "Tu turno")
            linea(f"Sueldo al año (pide {_m(pedido_ref)})", (mx, my + 62), 18, w=480)
            linea("Años de contrato", (mx + 540, my + 62), 18, w=280)
            _caja(screen, rects['salario'], _m(neg['salario']), 'verde' if neg['salario'] >= pedido_ref else 'blanco')
            _caja(screen, rects['anios'], str(neg['anios']))
            pasos('sal_menos', 'sal_mas', MC.M_dinero(paso_sal))
            for k, t in (('anios_menos', '−'), ('anios_mas', '+')):
                draw_button(screen, rects[k], t, rects[k].collidepoint(mouse_pos))
            draw_button(screen, rects['clau_ciclo'],
                        f"CLÁUSULA ×{neg['clausula_mult']:g}  ({_m(F._valor(j) * neg['clausula_mult'])})",
                        rects['clau_ciclo'].collidepoint(mouse_pos))
            M.boton(screen, rects['proponer'], "PROPONER CONTRATO", rects['proponer'].collidepoint(mouse_pos),
                    principal=True)
            linea("Cláusula más alta = pide más sueldo.", (mx + 500, my + 172), 16)
            linea("Con 32 o más firma hasta 2 años.", (mx + 500, my + 196), 16)
            linea("Costo total del contrato", (mx + 500, my + 230), 16)
            linea(_m(neg['salario'] * neg['anios']), (mx + 500, my + 256), 24, 'negrita', M.TINTA)
        else:
            paso("La mesa se levanta", "Hecho")
            if not neg.get('acuerdo_club', True):
                frase = "El club lo analiza: respuesta por correo."
            elif not neg.get('acuerdo_jugador', True):     # v4.4.0
                frase = ("El jugador lo analiza: respuesta por correo." if (neg.get('msg') or ('', ''))[1] == 'azul'
                         else "El jugador dijo que no. Otro día será.")
            elif (neg.get('msg') or ('', ''))[1] == 'rojo':
                frase = "No hubo trato. Cada uno a su casa."
            else:
                frase = "Trato cerrado. Que traigan la camiseta."
            M.vacio(screen, (R_JUG.x, R_JUG.y + 40, R_JUG.width, R_JUG.height - 40), 'sobre', frase,
                    "Pulsa VOLVER.")

        orden_foco = _orden_foco(neg['etapa'], modo)
        marcar(screen, rects[orden_foco[int(estado.get(f"foco_neg_{neg['etapa']}", 0) or 0) % len(orden_foco)]])
        return None
    except Exception as e:
        logger.error(f"Error en negociacion_screen: {e}", exc_info=True)
        estado.pop('neg', None)
        return 'league_screen'
