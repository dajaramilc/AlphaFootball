# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Negociación (Pygame)
v2.9.0: fichar ya no es directo. 1) oferta al club (acepta, rechaza con contraoferta o
se paga la cláusula); 2) contrato con el jugador (salario anual, años y cláusula).
En pantalla: el jugador a la izquierda, la conversación arriba (ellos y tú, cada uno de su lado) y la mesa abajo, con tu oferta puesta en
una regla junto al precio, la cláusula, lo que pidieron y tu caja. Las renovaciones usan solo el paso 2. Estado en estado['neg'] (negociacion.iniciar_negociacion).
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import finanzas as F, negociacion as N
from alpha_football.cantera_vida import pot_texto
from alpha_football.posiciones import texto_puestos
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion
from alpha_football.ui.entrada_monto import editar_valor

logger = logging.getLogger(__name__)

R_INFO = pygame.Rect(24, 116, 360, 580)          # el jugador
R_FOTO = pygame.Rect(24, 116, 360, 250)          # su foto: un clic abre la ficha
R_CLUB = pygame.Rect(400, 112, 856, 276)         # la conversación
R_JUG = pygame.Rect(400, 398, 856, 298)          # la mesa: lo que propones
MAX_CHARLA = 12
CLAUSULAS = [1.5, 2.0, 3.0]


def _orden_foco(etapa: str, modo: str = '') -> list:
    """v4.2.0: botones que recorre el teclado en cada etapa (el primero tiene el foco al entrar)."""
    if modo == 'prestamo' and etapa == 'jugador':      # préstamo: mismo contrato, solo PROPONER
        return ['proponer', 'volver', 'favorito', 'ficha']
    return {'club': ['ofertar', 'clausula', 'monto_menos', 'monto_mas', 'volver', 'favorito', 'ficha'],
            'jugador': ['proponer', 'sal_menos', 'sal_mas', 'anios_menos', 'anios_mas', 'clau_ciclo', 'volver', 'favorito', 'ficha'],
            }.get(etapa, ['volver', 'ficha'])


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
        'favorito': pygame.Rect(R_INFO.x + 20, R_INFO.bottom - 56, R_INFO.width - 40, 44),   # v0.4.27.0 (tecla F)
        'ficha': pygame.Rect(R_FOTO),                       # la foto (tecla V)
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
    pygame.draw.rect(screen, M.TINTA if color == 'verde' else M.PAPEL, rect)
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
    """La conversación sobre el escritorio: ellos a la izquierda en papel, tú a la derecha en tinta; lo último, abajo."""
    j, club, mi = neg['jugador'], neg['club'], estado.get('mi_equipo')
    con_club = neg['etapa'] == 'club' or not neg.get('acuerdo_club', True)
    ellos, yo = pygame.Rect(R_CLUB.x, R_CLUB.bottom - 146, 136, 136), pygame.Rect(R_CLUB.right - 136, R_CLUB.bottom - 146, 136, 136)
    if con_club and club is not None:
        M.insignia(screen, club, ellos.center, 136)
    else:
        MC.cara(screen, ellos, estado, j, club or (mi if neg['modo'] == 'renovar' else None), 1.45)
    M.insignia(screen, mi, yo.center, 136)
    intentos = sum(1 for q, _t, _m in neg.get('charla', []) if q == 'tu')
    M.texto(screen, f"Propuestas: {intentos}. Puedes insistir sin límite", (R_CLUB.right, R_CLUB.y + 14), 17, 'negrita', MC.AZUL_CLARO, 'midright')
    y, x0, x1 = R_CLUB.bottom - 12, ellos.right + 24, yo.x - 24
    frases = [('ellos', _saludo(neg), False)] + list(neg.get('charla', []))
    k = MC.entrada(estado, 'charla', len(frases), 160)
    for i, (quien, texto, malo) in enumerate(reversed(frases)):
        lineas, px = M.lineas_que_caben(texto, 430, 19 if len(frases) > 1 else 28, 'negrita', 2 if len(frases) > 1 else 3, 15)
        ancho, paso = max(M.fuente(px, 'negrita').size(t)[0] for t in lineas) + 32, round(px * 1.18)
        alto = 16 + len(lineas) * paso
        if y - alto < R_CLUB.y + 28:
            break
        tuyo = quien == 'tu'
        r = pygame.Rect(x1 - ancho if tuyo else x0, y - alto, ancho, alto)
        if i == 0:
            r.y += round((1 - k) * 14)
        fondo = M.TINTA if tuyo else M.ROJO if malo else M.PAPEL
        punta = [(r.right - 1, r.bottom - 26), (r.right + 15, r.bottom - 8), (r.right - 1, r.bottom - 10)] if tuyo else \
            [(r.x, r.bottom - 26), (r.x - 16, r.bottom - 8), (r.x, r.bottom - 10)]
        pygame.draw.rect(screen, fondo, r)
        if i < 2:                                            # solo lo último sale de una boca
            M.poligono(screen, punta, fondo)
        for n, t in enumerate(lineas):
            M.texto(screen, t, (r.x + 16, r.y + 8 + paso // 2 + n * paso), px, 'negrita', M.PAPEL if tuyo or malo else M.TINTA, 'midleft')
        y -= alto + 9


def _dibujar_jugador(screen, estado: dict, neg: dict, mouse_pos) -> None:
    """Por quién se negocia: la foto, la media y lo que cuesta tenerlo."""
    j, mi, modo = neg['jugador'], estado.get('mi_equipo'), neg['modo']
    dueno = neg['club'] or (mi if modo == 'renovar' else None)
    mundo.hoja(screen, MC.SECCION, R_INFO)
    f = R_FOTO
    MC.cara(screen, (f.x, f.y, f.width, f.height - 56), estado, j, dueno, 1.0, round((1 - MC.entrada(estado, 'mesa', id(j), 240)) * -50))
    if dueno is not None:
        M.insignia(screen, dueno, (f.right - 46, f.y + 48), 68)
    M.etiqueta(screen, "FICHA (V)", (f.x + 10, f.y + 10), 15, M.ROJO if f.collidepoint(mouse_pos) else MC.AZUL)
    banda = pygame.Rect(f.x, f.bottom - 56, f.width, 86)
    pygame.draw.rect(screen, M.TINTA, banda)
    d = M.texto(screen, j.overall, (banda.right - 12, banda.y + 45), 78, 'titulo', M.PAPEL, 'midright')
    w = d.x - banda.x - 26
    M.texto(screen, j.nombre, (banda.x + 14, banda.y + 15), 17, 'negrita', M.GRIS_CLARO, 'midleft', w, 14)
    MC.nombre(screen, j.apellido or j.nombre, (banda.x + 14, banda.y + 40), 34, 'titulo', M.PAPEL, 'midleft', w, 18)
    M.texto(screen, f"{texto_puestos(j)}, {j.edad} años, techo {pot_texto(j)}", (banda.x + 14, banda.y + 69), 17, 'negrita', MC.CELESTE, 'midleft', w, 14)
    x, ancho, y = R_INFO.x + 20, R_INFO.width - 40, banda.bottom + 26
    if modo != 'renovar':
        M.texto(screen, MC.comparacion(estado, j)[0], (x, y), 23, 'titulo', ancla='midleft', ancho=ancho, minimo=16)
        y += 34
    montos = (("Valor", F._valor(j)), ("Precio", N.precio_fichaje(j)), ("Cláusula", int(j.clausula or 0)))
    tope = max(1, *(v for _t, v in montos))
    for t, v in montos:                                       # tres barras a la misma escala
        M.texto(screen, t, (x, y), 17, 'negrita', ancla='midleft')
        M.texto(screen, _m(v), (x + ancho, y), 19, 'negrita', ancla='midright')
        pygame.draw.rect(screen, M.TONO, (x, y + 12, ancho, 6))
        pygame.draw.rect(screen, MC.AZUL, (x, y + 12, round(ancho * v / tope), 6))
        y += 34
    M.texto(screen, "Hoy gana", (x, y), 17, 'negrita', ancla='midleft')
    M.texto(screen, f"{_m(j.salario)} al año", (x + ancho, y), 19, 'negrita', ancla='midright', ancho=ancho - 90)
    y += 28
    anios = int(j.contrato_anios or 0)
    M.texto(screen, "Contrato", (x, y), 17, 'negrita', ancla='midleft')
    d = M.texto(screen, f"{anios} año{'s' if anios != 1 else ''}", (x + ancho, y), 19, 'negrita', M.ROJO if anios <= 1 else M.TINTA, 'midright')
    for k in range(5):
        pygame.draw.rect(screen, MC.AZUL if k < anios else M.TONO, (d.x - 116 + k * 21, y - 8, 17, 16))


def _regla(screen, r: pygame.Rect, neg: dict, precio: int, caja: int) -> None:
    """Tu oferta sobre una regla de plata, con el precio, la cláusula y lo que pidieron marcados; en rojo, lo que tu caja no paga."""
    oferta, clau, contra = int(neg['monto'] or 0), int(neg['jugador'].clausula or 0), int(neg.get('contra_club') or 0)
    tope = max(1.0, max(precio, clau, contra) * 1.12)

    def px(v):
        return r.x + round(r.width * min(1.0, v / tope))
    pygame.draw.rect(screen, M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, px(min(oferta, max(0, caja))) - r.x, r.height))
    if oferta > caja:
        falta = pygame.Rect(px(max(0, caja)), r.y, px(oferta) - px(max(0, caja)), r.height)
        pygame.draw.rect(screen, M.ROJO, falta)
        M.rayas(screen, falta, (224, 90, 112))
    pygame.draw.rect(screen, M.TINTA, r, 2)
    marcas = [(precio, f"Precio {MC.M_dinero(precio)}", M.TINTA), (clau, f"Cláusula {MC.M_dinero(clau)}", M.TINTA),
              (caja, f"Tu caja {MC.M_dinero(caja)}" + (" →" if caja > tope else ""), MC.AZUL)]
    if contra:
        marcas.append((contra, f"Pidieron {MC.M_dinero(contra)}", M.ROJO))
    marcas.sort(key=lambda m: m[0])
    anchos = [M.fuente(17, 'negrita').size(t)[0] + 18 for _v, t, _c in marcas]
    centros, borde = [], r.x
    for (v, _t, _c), w in zip(marcas, anchos):                # cada rótulo bajo su marca, corrido si se pisa con el de al lado
        c = max(px(v), borde + w // 2)
        centros.append(c)
        borde = c + w // 2
    borde = r.right
    for i in range(len(marcas) - 1, -1, -1):
        centros[i] = min(centros[i], borde - anchos[i] // 2)
        borde = centros[i] - anchos[i] // 2
    for (v, t, color), c in zip(marcas, centros):
        x = px(v)
        pygame.draw.rect(screen, color, (x - 2, r.y - 5, 4, r.height + 10))
        pygame.draw.line(screen, color, (x, r.bottom + 5), (c, r.bottom + 13), 2)
        M.texto(screen, t, (c, r.bottom + 23), 17, 'negrita', color, 'center')


def _dibujar_final(screen, estado: dict, neg: dict, frase: str) -> None:
    """Cómo terminó: con trato, el viaje de un escudo a otro; si lo piensan o dijeron que no, el jugador esperando."""
    j, club, mi = neg['jugador'], neg['club'], estado.get('mi_equipo')
    cerrado = neg.get('acuerdo_club', True) and neg.get('acuerdo_jugador', True) and (neg.get('msg') or ('', ''))[1] != 'rojo'
    y = R_JUG.y + 122
    foto = pygame.Rect(R_JUG.centerx - 62, R_JUG.y + 50, 124, 140)
    k = MC.entrada(estado, 'final_mesa', id(neg), 600)
    if club is not None:
        M.insignia(screen, club, (R_JUG.x + 200, y), 110)
    pygame.draw.rect(screen, M.TINTA, foto.inflate(8, 8))
    MC.cara(screen, foto, estado, j, mi if cerrado else club, 1.25)
    M.insignia(screen, mi, (R_JUG.right - 200, y), 110)
    x0, x1 = foto.right + 14, R_JUG.right - 270
    if cerrado and neg['modo'] != 'renovar':
        for a, b in ((R_JUG.x + 270, foto.x - 14), (x0, x1)):
            punta = a + round((b - a) * k)
            pygame.draw.line(screen, M.TINTA, (a, y), (max(a, punta - 12), y), 8)
            M.poligono(screen, [(punta - 20, y - 14), (punta, y), (punta - 20, y + 14)], M.TINTA)
    elif not cerrado:
        for a, b in ((R_JUG.x + 270, foto.x - 14), (x0, x1)):
            for x in range(a, b, 20):
                pygame.draw.line(screen, M.TINTA, (x, y), (min(b, x + 9), y), 5)
    M.texto(screen, frase, (R_JUG.centerx, R_JUG.bottom - 62), 34, 'titulo', ancla='center', ancho=R_JUG.width - 40)
    M.texto(screen, "Pulsa VOLVER.", (R_JUG.centerx, R_JUG.bottom - 26), 18, 'negrita', ancla='center')


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna la pantalla de origen al terminar/cancelar, o None para seguir aquí."""
    if not estado.get('ficha_mercado'):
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
        pedido_ref = N.salario_pedido(j, modo, neg['clausula_mult'], estado=estado, club=club)
        paso_sal = max(5_000, int(pedido_ref * 0.05))

        def salir():
            destino = neg.get('volver', 'league_screen')
            estado.pop('neg', None)
            return destino

        # v4.2.0: ← → / Tab recorren los botones de la etapa, Enter los pulsa (los dígitos siguen al monto)
        from alpha_football.ui.foco import traducir_eventos, marcar
        orden_foco = _orden_foco(neg['etapa'], modo)
        eventos = list(pygame.event.get())
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        _foco, eventos = traducir_eventos(estado, f"foco_neg_{neg['etapa']}", [rects[k] for k in orden_foco], eventos)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                return salir()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_f:      # v0.4.27.0: F = agregar / quitar de favoritos
                _favorito(estado, neg, j)
                continue
            if (ev.type == pygame.KEYDOWN and ev.key == pygame.K_v) or \
                    (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and R_FOTO.collidepoint(ev.pos)):
                MC.abrir_ficha(estado, j, club or (mi if modo == 'renovar' else None), f"Precio {MC.M_dinero(precio)}")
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
                    ok, msg, contra = N.evaluar_contrato(j, neg['salario'], neg['anios'], neg['clausula_mult'], modo, estado, club)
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
        titulo = {"renovar": "Renovación", "prestamo": "Préstamo"}.get(modo, "Negociación")
        MC.cabecera(screen, estado, 'negociacion_screen', mouse_pos, rects['volver'], titulo, "VOLVER" if neg['etapa'] == 'hecho' else "CANCELAR")
        M.texto(screen, f"Masa salarial {_m(F.masa_salarial(mi, estado))} al año", (1256, MC.Y_LENGUAS + 20), 18, 'negrita', MC.AZUL_CLARO, 'midright')
        _dibujar_jugador(screen, estado, neg, mouse_pos)
        from alpha_football.ui.ficha_jugador import dibujar_boton_favorito, puede_ser_favorito
        dibujar_boton_favorito(screen, rects['favorito'], estado, j, mouse_pos)
        aviso_fav = neg.get('msg_fav')
        if aviso_fav and pygame.time.get_ticks() < aviso_fav[1]:
            M.texto(screen, aviso_fav[0], (R_INFO.x + 20, rects['favorito'].y - 13), 16, 'negrita', ancla='midleft', ancho=R_INFO.width - 40, minimo=14)
        elif puede_ser_favorito(estado, j):
            M.texto(screen, "Tecla F: favorito", (R_INFO.x + 20, rects['favorito'].y - 13), 15, 'texto', M.GRIS, 'midleft')

        _dibujar_charla(screen, estado, neg)

        mx, my = R_JUG.x + 20, R_JUG.y

        def linea(t, pos, px=18, estilo='texto', color=M.TINTA, w=None):
            M.texto(screen, t, pos, px, estilo, color, 'midleft', w or R_JUG.right - 20 - pos[0])

        def paso(t, derecha):
            mundo.hoja(screen, MC.SECCION, R_JUG, mundo.MANILA)
            d = M.texto(screen, derecha, (R_JUG.right - 20, R_JUG.y + 24), 18, 'negrita', M.ROJO, 'midright')
            M.texto(screen, t, (mx, R_JUG.y + 25), 30, 'titulo', ancla='midleft', ancho=d.x - mx - 16, minimo=18)

        def pasos(menos, mas, cuanto):
            M.boton(screen, rects[menos], f"− {cuanto}", rects[menos].collidepoint(mouse_pos))
            M.boton(screen, rects[mas], f"+ {cuanto}", rects[mas].collidepoint(mouse_pos))

        etapa = neg['etapa']
        if etapa == 'club' and modo == 'prestamo':
            # préstamo: % del sueldo que pagas (de 10 en 10) y duración 6 meses / 1 año
            from alpha_football import prestamos as PR
            paso(f"Paso 1 de 2: préstamo de {club.nombre}", "Tu turno")
            linea("Qué parte de su sueldo pagas tú", (mx, my + 62))
            _caja(screen, rects['monto'], f"{neg['pct']}%", 'verde')
            pasos('monto_menos', 'monto_mas', f"{PR.PCT_PASO} puntos")
            barra = pygame.Rect(mx, my + 152, R_JUG.width - 40, 18)
            tuyo = pygame.Rect(barra.x, barra.y, barra.width * neg['pct'] // 100, barra.height)
            pygame.draw.rect(screen, M.PAPEL, barra)
            pygame.draw.rect(screen, M.TINTA, tuyo)
            pygame.draw.rect(screen, M.TINTA, barra, 2)
            linea(f"Tú pones {_m(j.salario * neg['pct'] // 100)} al año", (mx, my + 188), 18, 'negrita')
            M.texto(screen, f"y ellos, {_m(j.salario - j.salario * neg['pct'] // 100)}", (barra.right, my + 188), 18, 'negrita', ancla='midright')
            M.boton(screen, rects['ofertar'], "PEDIR", rects['ofertar'].collidepoint(mouse_pos), principal=True)
            M.boton(screen, rects['clausula'], f"DURACIÓN: {'6 MESES' if neg['meses'] == 6 else '1 AÑO'} (cambiar)",
                        rects['clausula'].collidepoint(mouse_pos))
        elif etapa == 'club':
            paso(f"Paso 1 de 2: oferta a {club.nombre}", "Tu turno")
            linea("Tu oferta: escribe la cifra o súbela y bájala de a 5%", (mx, my + 62))
            _caja(screen, rects['monto'], _m(neg['monto']), 'verde')
            pasos('monto_menos', 'monto_mas', MC.M_dinero(paso_monto))
            _regla(screen, pygame.Rect(mx, my + 154, R_JUG.width - 40, 18), neg, precio, int(mi.balance))
            M.boton(screen, rects['ofertar'], "OFERTAR", rects['ofertar'].collidepoint(mouse_pos), principal=True)
            M.boton(screen, rects['clausula'], f"PAGAR CLÁUSULA ({_m(j.clausula)})",
                        rects['clausula'].collidepoint(mouse_pos))
        elif etapa == 'jugador' and modo == 'prestamo':
            # préstamo: sigue con su contrato; solo hay que convencer al jugador
            paso("Paso 2 de 2: convence al jugador", "Tu turno")
            linea("Se queda", (mx, my + 82), 20, 'negrita')
            for k in range(12):                              # un cuadro por mes
                m = pygame.Rect(mx + 130 + k * 42, my + 66, 36, 32)
                pygame.draw.rect(screen, M.TINTA if k < neg['meses'] else M.PAPEL, m)
                pygame.draw.rect(screen, M.TINTA, m, 2)
            linea("6 meses" if neg['meses'] == 6 else "1 año", (mx + 646, my + 83), 30, 'titulo')
            linea("Su sueldo", (mx, my + 142), 20, 'negrita')
            barra = pygame.Rect(mx + 130, my + 126, 498, 32)
            pygame.draw.rect(screen, M.PAPEL, barra)
            pygame.draw.rect(screen, M.TINTA, (barra.x, barra.y, barra.width * neg['pct'] // 100, barra.height))
            pygame.draw.rect(screen, M.TINTA, barra, 2)
            linea(f"pagas {neg['pct']}%", (mx + 646, my + 143), 30, 'titulo')
            linea("El contrato sigue siendo el mismo.", (mx, my + 186), 18)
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
                M.boton(screen, rects[k], t, rects[k].collidepoint(mouse_pos))
            M.boton(screen, rects['clau_ciclo'],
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
            _dibujar_final(screen, estado, neg, frase)

        orden_foco = _orden_foco(neg['etapa'], modo)
        if estado.get('ficha_mercado'):
            MC.dibujar_ficha(screen, estado, mouse_pos)
            return None
        marcar(screen, rects[orden_foco[int(estado.get(f"foco_neg_{neg['etapa']}", 0) or 0) % len(orden_foco)]])
        return None
    except Exception as e:
        logger.error(f"Error en negociacion_screen: {e}", exc_info=True)
        estado.pop('neg', None)
        return 'league_screen'
