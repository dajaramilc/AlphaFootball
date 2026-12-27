# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Objetivos de la directiva (Pygame)
v2.8.0: objetivo de la temporada, cómo vas, confianza de la directiva, qué pasa si lo
cumples o no, e historial de objetivos de temporadas anteriores.
v4.6.0: objetivos financieros con barras (masa salarial y saldo), reglas en un overlay "?",
barra de calificación de DT, espaldarazo financiero (deuda) y ofertas de otros clubes.
v4.7.0: secciones Local/Internacional/Finanzas/Marca/Juveniles; sin historial ni ofertas (van en OFERTAS DT).
v4.7.0: el botón del espaldarazo se movió a FINANZAS.
Ahora manda la confianza: la cara del presidente, la cifra y qué pasaría si cerrara hoy. A la derecha, los OBLIGATORIOS (la liga
con los escudos en su puesto y las finanzas; cuestan el puesto) y los EXTRA (solo calificación), cada uno con su avance
dibujado, qué ganas o pierdes y un botón que lleva a arreglarlo.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import directiva as D
from alpha_football.ui import explicaciones as EXP, finanzas_comun as FC, manga as M, mercado_comun as MC, mundo, oficina_comun as O

logger = logging.getLogger(__name__)

# la confianza a la izquierda; a la derecha, los obligatorios en dos hojas y los extra en cinco tiras; termina en y=696
R_TOP = pygame.Rect(24, 110, 380, 584)
R_LOCAL = pygame.Rect(428, 148, 406, 252)
R_FIN = pygame.Rect(850, 148, 406, 252)
R_INTER, R_NAC, R_MARCA, R_JUV, R_CIUDAD = (pygame.Rect(428, 450 + i * 49, 828, 45) for i in range(5))
R_AYUDA_META = pygame.Rect(R_LOCAL.right - 46, R_LOCAL.y + 10, 34, 32)
R_REGLAS = pygame.Rect(190, 96, 900, 520)
R_ENTENDIDO = pygame.Rect(R_REGLAS.right - 218, R_REGLAS.bottom - 60, 200, 44)


def rect_boton(tarjeta: pygame.Rect) -> pygame.Rect:
    """El botón «arréglalo» de una hoja (abajo a la derecha) o de una tira (al final)."""
    if tarjeta.width > 500:
        return pygame.Rect(tarjeta.right - 154, tarjeta.y + 5, 146, tarjeta.height - 10)
    return pygame.Rect(tarjeta.right - 184, tarjeta.bottom - 46, 170, 34)


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def acciones(estado: dict, c: dict) -> dict:
    """{tarjeta: (texto del botón, adónde)}; la tarjeta sin objetivo no tiene botón."""
    out = {'local': ("MEJORAR EL ONCE", 'equipo'),
           'fin': (("VENDER JUGADORES", 'contratos') if c['saldo'] - c['deuda'] < c['minimo']
                   else ("VER CONTRATOS", 'contratos'))}
    if D.definir_objetivo_copa(estado):
        out['inter'] = ("VER LA COPA", 'copa')
    if D.definir_objetivo_nacional(estado):
        out['nac'] = ("VER LA LLAVE", 'copa_nac')
    om, oj = D.definir_objetivo_marca(estado), D.definir_objetivo_juveniles(estado)
    if om:
        out['marca'] = {'estrella': ("FICHAR", 'buscador'), 'valor': ("PATROCINIOS", 'patrocinios')}.get(
            om.get('tipo'), ("VER FINANZAS", 'resumen'))
    if oj:
        out['juv'] = {'fichar_joven': ("FICHAR", 'buscador'), 'edad': ("VER CONTRATOS", 'contratos')}.get(
            oj.get('tipo'), ("VER CANTERA", 'cantera'))
    if D.definir_objetivo_ciudad(estado):
        out['ciudad'] = ("IR A LA CIUDAD", 'ciudad')
    return out


_RECTS = {'local': R_LOCAL, 'fin': R_FIN, 'inter': R_INTER, 'nac': R_NAC, 'marca': R_MARCA, 'juv': R_JUV, 'ciudad': R_CIUDAD}


def texto_pedido(ped: dict, jugados: int, puntos: int = 0) -> str:
    """v3.1.0: el plazo de un pedido se cuenta en partidos de liga del user."""
    quedan = max(0, int(ped.get('hasta', 0)) - int(jugados))
    if ped.get('tipo') == 'ultimatum':
        llevas = int(puntos) - int(ped.get('puntos_ini', 0))
        return f"ULTIMÁTUM: {llevas}/{ped.get('puntos')} puntos (quedan {quedan} partido{'s' if quedan != 1 else ''})"
    return f"Pedido: {ped['texto']} (quedan {quedan} partido{'s' if quedan != 1 else ''})"


def color_barra_tope(frac: float) -> str:
    """v4.6.0: verde hasta el 85% del tope, dorado hasta el 100%, rojo por encima."""
    return 'verde' if frac < 0.85 else 'dorado' if frac <= 1.0 else 'rojo'


def _veredicto(screen, estado, liga, mi, c) -> None:
    """La hoja negra de la directiva: la cara del presidente, la confianza en grande y qué pasaría si cerrara hoy."""
    from alpha_football.ui import laminas as L
    r = R_TOP
    nivel, titular, porque = FC.veredicto(estado, c)
    conf, cal = D.confianza(estado), D.calif_dt(estado)
    malo = conf < 45
    mundo.hoja(screen, O.SECCION, r, M.TINTA)
    foto = pygame.Rect(r.x + 10, r.y + 10, r.width - 20, 186)
    O.persona(screen, foto, L.presidente(estado), MC.color_club(mi))
    O.chincheta(screen, r.centerx, r.y + 6, radio=9)
    x, ancho = r.x + 22, r.width - 44
    letra = M.ROJO_CLARO if malo else M.PAPEL
    d = M.texto(screen, MC.contar(estado, 'confianza', conf), (x, r.y + 262), 132, 'titulo', letra, 'midleft')
    M.texto(screen, "Confianza", (d.right + 16, r.y + 238), 34, 'titulo', M.PAPEL, 'midleft', r.right - d.right - 36)
    M.texto(screen, D.texto_confianza(conf), (d.right + 16, r.y + 272), 26, 'negrita', O.ACENTO if not malo else M.ROJO_CLARO, 'midleft')
    paso = ancho / 10
    for i in range(10):                                        # diez tacos: el que va a medias, a medias
        q = pygame.Rect(round(x + i * paso), r.y + 318, round(paso) - 5, 18)
        pygame.draw.rect(screen, (70, 70, 70), q)
        lleno = max(0.0, min(1.0, conf / 10 - i))
        pygame.draw.rect(screen, M.ROJO_CLARO if malo else O.ACENTO, (q.x, q.y, round(q.width * lleno), q.height))
    EXP.registrar((x, r.y + 204, ancho, 136), 'confianza')
    y = O.titular(screen, titular, (x, r.y + 350, ancho, 74), 38, 2, M.PAPEL if nivel == 'bien' else M.ROJO_CLARO, 22, False)
    O.renglones(screen, porque, x, y + 6, ancho, 18, 'negrita', M.GRIS_CLARO)
    ped = D.pedido_activo(estado)
    q = pygame.Rect(r.x + 12, r.y + 474, r.width - 24, 48)
    if ped:
        pygame.draw.rect(screen, O.NOTA, q)
        O.renglones(screen, texto_pedido(ped, D._jugadas(liga, mi), mi.puntos), q.x + 12, q.y + 4, q.width - 24, 18, 'negrita', M.TINTA)
    else:
        M.texto(screen, "Sin pedido urgente. Respira.", (x, q.centery), 18, 'negrita', M.GRIS_CLARO, 'midleft', ancho)
    y = r.y + 542
    M.texto(screen, "Calificación de DT", (x, y), 19, 'negrita', M.PAPEL, 'midleft')
    M.texto(screen, cal, (x + ancho, y - 1), 32, 'titulo', M.ROJO_CLARO if cal < 40 else M.PAPEL, 'midright')
    M.barra(screen, (x, y + 17, ancho, 10), cal / 100, 1.0, M.ROJO_CLARO if cal < 40 else M.PAPEL, (70, 70, 70))
    EXP.registrar((x, y - 16, ancho, 46), 'calificacion_dt')


def _marcador(screen, rect: pygame.Rect, liga, pos: int, meta: int, jugado: bool, mi) -> None:
    """La tabla de hoy en una fila de escudos: sobre papel oscuro los puestos que cumplen, tú en alto y la raya de la meta."""
    orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
    ancho = rect.width / max(1, len(orden))
    alto = min(30, round(ancho) - 3)
    pygame.draw.rect(screen, O.MANILA, (rect.x - 4, rect.y, round(ancho * meta) + 4, rect.height))
    for i, eq in enumerate(orden):
        x, mio = rect.x + ancho * (i + .5), eq is mi or eq.id == mi.id
        if mio:
            pygame.draw.rect(screen, (M.TINTA if pos <= meta or not jugado else M.ROJO), (x - ancho / 2, rect.y - 6, ancho, rect.height + 12))
        if alto >= 14:
            M.insignia(screen, eq, (x, rect.centery), alto)
        else:
            pygame.draw.rect(screen, M.PAPEL if mio else M.APAGADO, (x - 4, rect.centery - 5, 8, 10))
    fin = rect.x + round(meta * ancho)
    pygame.draw.line(screen, M.ROJO, (fin, rect.y - 8), (fin, rect.bottom + 8), 4)


def _liga(screen, estado, liga, mi, c) -> None:
    r, obj = R_LOCAL, c['obj']
    mundo.hoja(screen, O.SECCION, r, O.CREMA)
    x, ancho = r.x + 16, r.width - 32
    pos, meta, jugado = c['puesto'], c['meta'], c['jugados'] > 0
    M.texto(screen, "Local: la liga", (x, r.y + 27), 30, 'titulo', ancla='midleft')
    M.boton(screen, R_AYUDA_META, "?", R_AYUDA_META.collidepoint(pygame.mouse.get_pos()))
    y = O.renglones(screen, obj.get('texto', 'Sin meta'), x, r.y + 46, ancho, 20, maximo=1, minimo=14)
    if obj.get('escalon'):
        from alpha_football.crecimiento import nombre_escalon
        nombre = nombre_escalon(obj['escalon']).lower()
        O.renglones(screen, f"Piden por el nombre: un club {nombre} no tiene excusas." if obj.get('por_tamano')
                    else f"Piden según el tamaño del club: {nombre}.", x, y - 1, ancho, 16, 'texto', O.CAFE, 1)
    if jugado:
        d = M.texto(screen, f"{pos}º", (x, r.y + 112), 54, 'titulo', M.ROJO if pos > meta else M.TINTA, 'midleft')
        faltan = pos - meta
        que = (f"Te falta{'n' if faltan != 1 else ''} {faltan} puesto{'s' if faltan != 1 else ''} para el {meta}º." if faltan > 0
               else f"Dentro de la meta: {meta}º o mejor.")
        M.texto(screen, que, (d.right + 12, r.y + 112), 19, 'negrita', M.ROJO if faltan > 0 else M.TINTA, 'midleft', r.right - d.right - 28)
    else:
        M.texto(screen, f"Aún no rueda. La raya es el {meta}º.", (x, r.y + 112), 24, 'titulo', ancla='midleft', ancho=ancho)
    _marcador(screen, pygame.Rect(x, r.y + 150, ancho, 34), liga, pos, meta, jugado, mi)
    ref = int(obj.get('presupuesto_ref', 0) or 0)
    ancho = rect_boton(r).x - x - 8
    M.texto(screen, f"Cumples: +{FC.dinero(ref * D.PREMIO['cumplido'])}", (x, r.bottom - 38), 17, 'negrita', ancla='midleft', ancho=ancho)
    previa = (estado.get('datos_carrera') or {}).get('advertencia_dt')
    M.texto(screen, f"Fallas: −{FC.dinero(abs(ref * D.PREMIO['fallado']))} y " + ("a la calle" if previa else "aviso"),
            (x, r.bottom - 17), 17, 'negrita', M.ROJO, 'midleft', ancho, MC.minimo())


def _finanzas(screen, estado, c) -> None:
    r = R_FIN
    mundo.hoja(screen, O.SECCION, r, O.CREMA)
    x, ancho = r.x + 16, r.width - 32
    M.texto(screen, "Finanzas: sueldos y caja", (x, r.y + 27), 30, 'titulo', ancla='midleft', ancho=ancho)

    def dato(y, rotulo, valor, frac, raya, malo, t, claves):
        M.texto(screen, rotulo, (x, y), 18, 'negrita', ancla='midleft')
        M.texto(screen, valor, (x + ancho, y), 24, 'titulo', M.ROJO if malo else M.TINTA, 'midright', ancho - 120)
        q = pygame.Rect(x, y + 15, ancho, 14)
        M.barra(screen, q, frac, 1.0, M.ROJO if malo else M.TINTA, (214, 204, 184))
        if raya is not None:
            xx = q.x + round(q.width * raya)
            pygame.draw.line(screen, M.ROJO, (xx, q.y - 2), (xx, q.bottom + 5), 4)
        O.renglones(screen, t, x, y + 34, ancho, 16, 'negrita' if malo else 'texto', M.ROJO if malo else O.CAFE, 1, 14)
        for i, (clave, alto) in enumerate(claves):
            EXP.registrar((x, y - 12 + 34 * i, ancho, alto), clave)

    masa, tope = c['masa'], c['tope']
    pasado, cabe = bool(tope and masa > tope), max(tope, masa, 1) * 1.08
    dato(r.y + 62, "Sueldos al año", FC.dinero(masa), masa / cabe, tope / cabe if tope else None, pasado,
         f"Tope {FC.dinero(tope)}: te pasas por {FC.dinero(masa - tope)}." if pasado
         else f"Tope {FC.dinero(tope)}: te quedan {FC.dinero(c['libre'])}." if tope else "Sin tope de sueldos.", (('tope_salarial', 60),))
    saldo, minimo, deuda = c['saldo'], c['minimo'], c['deuda']
    neto = saldo - deuda
    corto, cabe = neto < minimo, max(neto, minimo, 1) * 1.08
    t = (f"Debes {FC.dinero(deuda)}. " if deuda else "") + f"Mínimo al cierre {FC.dinero(minimo)}: "
    t += f"te faltan {FC.dinero(minimo - neto)}." if corto else f"te sobran {FC.dinero(neto - minimo)}."
    if corto and c['proyeccion'] >= minimo:
        t += f" Llegarías con {FC.dinero(c['proyeccion'])}."
    dato(r.y + 134, "Caja hoy", FC.dinero(saldo), max(0, neto) / cabe, max(0, minimo) / cabe, corto, t, (('presupuesto', 34), ('saldo_minimo', 26)))
    ancho = rect_boton(r).x - x - 8
    M.texto(screen, "Fallas: aviso o a la calle", (x, r.bottom - 38), 17, 'negrita', M.ROJO, 'midleft', ancho, MC.minimo())
    M.texto(screen, "Pasas el tope: un año sin fichar", (x, r.bottom - 17), 17, 'negrita', M.ROJO, 'midleft', ancho, MC.minimo())


def _camino(screen, x: int, y: int, ancho: int, pasos: int, va: int, fuera: bool) -> None:
    """Las rondas hasta la meta: las andadas, llenas; la meta, con su banderita."""
    paso = ancho / max(1, pasos)
    pygame.draw.line(screen, O.SOMBRA, (x, y), (x + ancho, y), 4)
    if va:
        pygame.draw.line(screen, M.TINTA, (x, y), (x + round(paso * min(va, pasos)), y), 6)
    for i in range(pasos + 1):
        c = (round(x + i * paso), y)
        pygame.draw.circle(screen, (M.ROJO if fuera and i == va else M.TINTA) if i <= va else O.SOMBRA, c, 9 if i == va else 7)
        if i > va:
            pygame.draw.circle(screen, O.CREMA, c, 4)
    xx = x + ancho
    pygame.draw.line(screen, M.TINTA, (xx, y - 6), (xx, y - 20), 3)
    M.poligono(screen, [(xx, y - 21), (xx + 16, y - 16), (xx, y - 10)], M.ROJO)


def _tacos(screen, x: int, y: int, ancho: int, frac: float) -> None:
    n = 8
    paso = ancho / n
    for i in range(n):
        q = pygame.Rect(round(x + i * paso), y - 7, round(paso) - 4, 14)
        pygame.draw.rect(screen, (214, 204, 184), q)
        lleno = max(0.0, min(1.0, frac * n - i))
        pygame.draw.rect(screen, M.TINTA, (q.x, q.y, round(q.width * lleno), q.height))


def _extra(screen, r, titulo: str, oc, situacion: str, avance, como: str, calif: tuple, vacio: str) -> None:
    """Una tira: qué piden, por dónde vas y qué se juega tu fama. `avance`: fracción o (rondas, por cuál va, eliminado)."""
    hecho, fuera = situacion == "CUMPLIDO", situacion == "FALLADO"
    O.tira(screen, r, False, False, O.CREMA if oc else O.HUESO)
    pygame.draw.rect(screen, O.VERDE if hecho else M.ROJO if fuera else M.TINTA if oc else O.SOMBRA, (r.x, r.y, 8, r.height))
    M.texto(screen, titulo, (r.x + 20, r.centery + 1), 23, 'titulo', M.TINTA if oc else O.CAFE, 'midleft', 134, 16)
    if not oc:
        M.texto(screen, vacio, (r.x + 162, r.centery), 17, 'negrita', O.CAFE, 'midleft', r.width - 180, MC.minimo())
        return
    ls, px = M.lineas_que_caben(oc['texto'], 212, 16, 'negrita', 2, MC.minimo())
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.x + 162, r.centery + (i - (len(ls) - 1) / 2) * 18), px, 'negrita', M.TINTA, 'midleft', 216, MC.minimo())
    x = r.x + 392
    if hecho or fuera:
        O.sello(screen, "HECHO" if hecho else "FALLADO", (x + 56, r.centery), 22, O.VERDE if hecho else M.ROJO)
        x, ancho = x + 122, 84
    elif isinstance(avance, tuple):
        _camino(screen, x + 10, r.centery + 6, 74, *avance)
        x, ancho = x + 114, 92
    else:
        _tacos(screen, x, r.centery, 98, avance)
        x, ancho = x + 108, 98
    ls, px = M.lineas_que_caben(como, ancho, 15, 'texto', 2, MC.minimo())
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, r.centery + (i - (len(ls) - 1) / 2) * 17), px, 'texto', O.CAFE, 'midleft', ancho + 4, MC.minimo())
    x = rect_boton(r).x - 12
    M.texto(screen, f"+{calif[0]}", (x, r.centery - 9), 17, 'negrita', O.VERDE, 'midright')
    M.texto(screen, f"−{calif[1]}", (x, r.centery + 10), 17, 'negrita', M.ROJO, 'midright')


def _avance_nacional(estado, oc) -> tuple:
    """(fracción, cómo vas, estado) de la meta de la copa nacional."""
    from alpha_football import copas_nacionales as NAC
    fase, fuera = NAC.fase_user(estado), NAC.eliminado(estado)
    if not fase:
        return 0.0, "Todavía no entras en juego.", "En curso"
    ia, im = NAC.ORDEN_FASES.index(fase), NAC.ORDEN_FASES.index(oc['fase'])
    como = f"Llegaste a: {fase}." if fuera or fase == 'Campeón' else f"Vas en: {fase}."
    return min(1.0, ia / im) if im else 1.0, como, "CUMPLIDO" if ia >= im else "FALLADO" if fuera else "En curso"


def _extras(screen, estado) -> None:
    from alpha_football import copas_nacionales as NAC
    oc = D.definir_objetivo_copa(estado)
    avance, como, situacion = 0.0, "", ""
    if oc:
        fase = estado.get('copa_mejor_fase_temp') or 'Fase de liga'
        ia, im = D._indice_fase_copa(fase), D._indice_fase_copa(oc['fase'])
        avance, como, situacion = (max(1, im), ia, False), f"Vas en: {fase.lower()}.", "CUMPLIDO" if ia >= im else "En curso"
    _extra(screen, R_INTER, "Internacional", oc, situacion, avance, como, (D.CALIF_COPA['cumplido'], abs(D.CALIF_COPA['fallado'])),
           "Este año, copa por televisión. Clasifica en tu liga para jugar la próxima.")
    oc = D.definir_objetivo_nacional(estado)
    avance, como, situacion = 0.0, "", ""
    if oc:
        _frac, como, situacion = _avance_nacional(estado, oc)
        fase, im = NAC.fase_user(estado), max(1, NAC.ORDEN_FASES.index(oc['fase']))
        avance = (im, NAC.ORDEN_FASES.index(fase) if fase else 0, situacion == "FALLADO")
    _extra(screen, R_NAC, "Copa nacional", oc, situacion, avance, como, (D.CALIF_COPA_NAC['cumplido'], abs(D.CALIF_COPA_NAC['fallado'])),
           "Tu país no tiene copa este año.")
    for r, titulo, oc2 in ((R_MARCA, "Marca", D.definir_objetivo_marca(estado)),
                           (R_JUV, "Juveniles", D.definir_objetivo_juveniles(estado)),
                           (R_CIUDAD, "Ciudad deportiva", D.definir_objetivo_ciudad(estado))):
        frac, como, situacion = 0.0, "", ""
        if oc2:
            hecho = D.cumplido_secundario(estado, oc2)
            frac, situacion = D.progreso_secundario(estado, oc2), "CUMPLIDO" if hecho else "En curso"
            como = "Ya cuenta." if hecho else f"Llevas el {round(frac * 100)} %."
            tipo = oc2.get('tipo')
            try:
                if hecho:
                    pass
                elif r is R_CIUDAD:
                    from alpha_football import ciudad
                    como = ciudad.avance_objetivo(estado, oc2)[1]
                elif tipo == 'camisetas':     # v0.4.27.0: la venta de camisetas, a la vista en Marca
                    from alpha_football.finanzas import cobrado_camisetas
                    como = f"Llevas {FC.dinero(cobrado_camisetas(estado, oc2.get('temporada')))}"
                elif tipo == 'valor':
                    from alpha_football.finanzas import valor_club
                    como = f"Vale {FC.dinero(valor_club(estado['mi_equipo'], estado) - D.deuda_espaldarazo(estado))} de {FC.dinero(oc2['meta'])}"
                elif tipo == 'partidos_u21':
                    como = f"Llevan {round(frac * oc2['meta'])} de {oc2['meta']}."
                elif tipo == 'edad':
                    como = f"Hoy: {D._edad_media(estado['mi_equipo'])}. Meta: {oc2['meta']}."
                else:
                    como = "Falta el fichaje."
            except Exception as e:
                logger.error(f"No se pudo resumir el objetivo de {titulo}: {e}")
        _extra(screen, r, titulo, oc2, situacion, frac, como, (D.CALIF_SECUNDARIO['cumplido'], abs(D.CALIF_SECUNDARIO['fallado'])),
               "La directiva no pide nada aquí. Aprovecha.")


def textos_reglas(estado: dict, liga, c: dict) -> dict:
    """Lo que dice la ventana «?»: {'finales': [(título, puesto, dinero, qué más, malo)], 'echan': [...], 'falla': [...]}."""
    obj, meta, n = c['obj'], int(c['meta']), len(liga.equipos)
    ref = int(obj.get('presupuesto_ref', 0) or 0)
    avisado = bool((estado.get('datos_carrera') or {}).get('advertencia_dt'))

    credito = (estado.get('datos_carrera') or {}).get('credito_titulo') == int(estado.get('temporada', 1) or 1)

    def dinero(clave: str) -> str:
        return ("−" if D.PREMIO[clave] < 0 else "+") + FC.dinero(abs(ref * D.PREMIO[clave]))
    finales = [("Superas", f"Quedas {meta - 1}.º o mejor" if meta > 2 else "Quedas campeón", dinero('superado'), "Confían más en ti", False)] if meta > 1 else []
    finales += [("Cumples", f"Quedas {meta}.º" if meta > 1 else "Quedas campeón", dinero('cumplido'), "Sigues tranquilo", False),
                ("Fallas", f"Quedas {meta + 1}.º o peor", dinero('fallado'), "Te despiden" if avisado and not credito else "Recibes un aviso", True)]
    echan = ["Fallas otra vez: ya tienes un aviso." if avisado else "Fallas dos temporadas seguidas."]
    if meta + D.PUESTOS_CATASTROFE <= n and not avisado:
        echan.append(f"Quedas {meta + D.PUESTOS_CATASTROFE}.º o peor con la confianza por debajo de {D.CONFIANZA_PERDON}.")
    if D._desciende(estado, n):
        echan.append("El equipo desciende.")
    falla = []
    if c['tope']:
        falla.append(f"Pagar más de {FC.dinero(c['tope'])} al año en sueldos. Consecuencia: un año sin fichar.")
    falla.append(f"Cerrar la temporada con menos de {FC.dinero(c['minimo'])} en caja.")
    if credito:
        echan = [echan[-1] + " Eso no lo salva nada."] if D._desciende(estado, n) else []
        echan.append("De lo demás te salva, por esta vez, el título de la temporada pasada.")
    return {'finales': finales, 'echan': echan, 'falla': falla}


def _reglas(screen, estado: dict, liga, c: dict, mouse_pos) -> None:
    """La ventana «?»: los tres finales posibles con su dinero, y debajo por qué te echan y qué más cuenta como fallar."""
    t = textos_reglas(estado, liga, c)
    M.ventana(screen, R_REGLAS, "¿Qué pasa al final de la temporada?")
    x, ancho = R_REGLAS.x + 18, R_REGLAS.width - 36
    w = (ancho - 14 * (len(t['finales']) - 1)) // len(t['finales'])
    for i, (titulo, puesto, dinero, mas, malo) in enumerate(t['finales']):
        r = pygame.Rect(x + i * (w + 14), R_REGLAS.y + 64, w, 168)
        color = M.ROJO if malo else M.TINTA
        pygame.draw.rect(screen, M.PAPEL, r)
        pygame.draw.rect(screen, color, r, 3)
        cab = pygame.Rect(r.x, r.y, r.width, 40)
        pygame.draw.rect(screen, color, cab)
        M.texto(screen, titulo, (cab.centerx, cab.centery + 1), 28, 'titulo', M.PAPEL, 'center')
        M.texto(screen, puesto, (r.centerx, r.y + 60), 19, 'negrita', ancla='center', ancho=w - 16)
        M.texto(screen, dinero, (r.centerx, r.y + 102), 46, 'titulo', color, 'center', w - 16)
        M.texto(screen, mas, (r.centerx, r.y + 146), 18, 'negrita', color, 'center', w - 16)
    y = R_REGLAS.y + 262
    for titulo, lineas in (("Te despiden si…", t['echan']), ("También es fallar…", t['falla'])):
        M.texto(screen, titulo, (x, y), 26, 'titulo', ancla='midleft')
        y += 26
        for ln in lineas:
            pygame.draw.rect(screen, M.ROJO, (x + 2, y - 4, 8, 8))
            M.texto(screen, ln, (x + 20, y), 18, 'texto', ancla='midleft', ancho=ancho - 24)
            y += 24
        y += 14
    M.boton(screen, R_ENTENDIDO, "ENTENDIDO (Esc)", R_ENTENDIDO.collidepoint(mouse_pos), principal=True, px=18)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna la siguiente pantalla o None para seguir aquí."""
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if liga is None or mi is None:
            return 'league_screen'
        obj = D.definir_objetivo(estado) or {}
        c = FC.cuentas(estado)
        botones = acciones(estado, c)
        mouse_pos = pygame.mouse.get_pos()
        reglas = bool(estado.get('objetivos_reglas_abierto'))
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            esc = ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
            if reglas:        # v4.6.0: overlay "?" con las reglas del objetivo
                if esc or clic:
                    estado.pop('objetivos_reglas_abierto', None)
                    reglas = False
                continue
            if esc or (clic and _volver().collidepoint(clic)):
                estado.pop('espaldarazo_msg', None)
                return 'league_screen'
            pestana = FC.evento_pestana(ev, 'objetivos')
            if pestana:
                return FC.abrir(estado, pestana)
            if (clic and R_AYUDA_META.collidepoint(clic)) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_i):
                estado['objetivos_reglas_abierto'] = reglas = True
            elif clic:
                for clave, (_t, adonde) in botones.items():
                    if rect_boton(_RECTS[clave]).collidepoint(clic):
                        return 'ciudad_screen' if adonde == 'ciudad' else FC.abrir(estado, adonde)

        mundo.fondo(screen, O.SECCION)
        mundo.cabecera(screen, O.SECCION, "Objetivos", mouse_pos, f"{liga.nombre}, temporada {estado.get('temporada', 1)}", mi, r_volver=_volver())
        FC.dibujar_pestanas(screen, 'objetivos', mouse_pos)
        _veredicto(screen, estado, liga, mi, c)
        d = mundo.cinta(screen, "Obligatorios", R_LOCAL.x, 110, M.ROJO, 24)
        M.texto(screen, "Te pueden costar el puesto", (d.right + 14, d.centery), 19, 'negrita', ancla='midleft')
        _liga(screen, estado, liga, mi, c)
        _finanzas(screen, estado, c)
        d = mundo.cinta(screen, "Extra", R_LOCAL.x, 412, M.TINTA, 24)
        M.texto(screen, "Solo mueven tu calificación", (d.right + 14, d.centery), 19, 'negrita', ancla='midleft')
        _extras(screen, estado)
        # el rojo, para lo primero que hay que arreglar
        urgente = ('fin' if (c['tope'] and c['masa'] > c['tope']) or c['saldo'] - c['deuda'] < c['minimo']
                   else 'local' if c['jugados'] and c['puesto'] > c['meta'] else None)
        for clave, (t, _adonde) in botones.items():
            rb = rect_boton(_RECTS[clave])
            M.boton(screen, rb, t, rb.collidepoint(mouse_pos), principal=clave == urgente and not reglas, px=17)

        if reglas:
            _reglas(screen, estado, liga, c, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en objetivos_screen: {e}", exc_info=True)
        return 'league_screen'
