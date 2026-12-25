# -*- coding: utf-8 -*-
"""Ventana para elegir al capitán, encima de Dirección o de Plantilla. Las reglas están en capitan.py; el estado vive en
estado['capitan_ventana'] = {'sel': id del que se mira}. ← → y Enter lo eligen, otro Enter le da la cinta, Esc cierra."""
from __future__ import annotations

from typing import Any, Optional

import pygame

from alpha_football import capitan as K, posiciones as PS
from alpha_football.ui import manga as M, navegacion, personajes
from alpha_football.vestuario import PERSONALIDAD_TXT

R_VENTANA = pygame.Rect(90, 58, 1100, 604)
R_CONFIRMAR = pygame.Rect(R_VENTANA.right - 298, R_VENTANA.bottom - 62, 280, 46)
R_CERRAR = pygame.Rect(R_CONFIRMAR.x - 202, R_CONFIRMAR.y, 190, 46)
CUANTOS, ALTO_CARTA = 5, 316
_Y = R_VENTANA.y + 62


def rect_carta(i: int, n: int = CUANTOS) -> pygame.Rect:
    ancho = (R_VENTANA.width - 36 - 12 * (n - 1)) // n
    return pygame.Rect(R_VENTANA.x + 18 + i * (ancho + 12), _Y, ancho, ALTO_CARTA)


def abrir(estado: dict, j: Any = None) -> None:
    """`j`: el que se mira al abrir; sin él, el capitán de hoy."""
    j = j or K.de(estado['mi_equipo'])
    estado['capitan_ventana'] = {'sel': j.id, 'pedido': j.id}
    navegacion.enfocar(R_CONFIRMAR)


def cerrar(estado: dict) -> None:
    estado.pop('capitan_ventana', None)


def lista(estado: dict) -> list:
    """Los cinco con más liderazgo; si no están, también el capitán de hoy y el que se vino a mirar."""
    mi, v = estado['mi_equipo'], estado['capitan_ventana']
    js = K.candidatos(mi, CUANTOS)
    for x in (K.elegido(mi), next((x for x in mi.jugadores if x.id == v.get('pedido')), None)):
        if x is not None and not any(x is y for y in js):
            js.append(x)
    return js


def manejar(estado: dict, teclas: list, click) -> Optional[str]:
    """`teclas`: códigos de tecla. Devuelve lo que hay que avisar cuando la cinta cambia de brazo."""
    v, js = estado['capitan_ventana'], lista(estado)
    for k in teclas:
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            cerrar(estado)
            return None
        if pygame.K_1 <= k < pygame.K_1 + len(js):
            v['sel'] = js[k - pygame.K_1].id
            navegacion.enfocar(R_CONFIRMAR)
    if not click:
        return None
    if R_CONFIRMAR.collidepoint(click):
        j = next((x for x in js if x.id == v['sel']), js[0])
        cerrar(estado)
        return K.nombrar(estado, j).get('texto')
    if R_CERRAR.collidepoint(click) or not R_VENTANA.collidepoint(click):
        cerrar(estado)
        return None
    for i, j in enumerate(js):
        if rect_carta(i, len(js)).collidepoint(click):
            v['sel'] = j.id
            navegacion.enfocar(R_CONFIRMAR)
    return None


def aporta(estado: dict, j: Any) -> str:
    r = K.rango(j)
    if r:
        sube = {1: "sube", 2: "sube", 3: "se nota", 4: "se nota", K.ALPHA: "se dispara"}[r]
        t = f"{K.RANGO[r]}: con él en la cancha, sus compañeros rinden un {K.porciento(r)} más. Al ganar, la moral {sube} (+{K.GANAR[r]}); al perder llega el {round(K.PERDER[r] * 100)} % del golpe."
        if r == 4:
            t += f" A ALPHA llega con {K.ALPHA_CINTA} partidos de cinta."
        return t
    if getattr(j, 'rasgo', None) and j.personalidad in ('polemico', 'mercenario'):
        return "No es líder y con ese carácter no lo será: la cinta le queda de adorno. No suma nada en la cancha."
    n, suma = K.capitania(estado)['camino'].get(str(j.id)) or (0, 0)
    lleva = f" Lleva {n}, con {suma / n:.1f}".replace('.', ',') + "." if n else ""
    return (f"Todavía no es líder: no suma nada en la cancha. Con {K.PARTIDOS_FORMARSE} partidos de capitán y un promedio de "
            f"{str(K.NOTA_FORMARSE).replace('.', ',')} se hace líder.{lleva}")


def la_talla(estado: dict, j: Any) -> str:
    """Lo que va a pasar partido a partido si queda corto para el club. Vacío si da la talla."""
    f = K.falta(estado, j)
    if not f:
        return ""
    return f"Le queda grande: el plantel perderá ánimo en cada partido ({'mucho' if f >= 3 else 'bastante' if f == 2 else 'un poco'}). "


def _apellido(j: Any) -> str:
    """Para empezar frase: «De Marcos», no «de Marcos»."""
    return j.apellido[:1].upper() + j.apellido[1:]


def pierde(estado: dict, j: Any) -> str:
    r = K.previsto(estado, j)
    viejo = r['viejo']
    if viejo is j and K.falta(estado, j):
        return la_talla(estado, j) + ("Busca a otro." if K.hay_mejor(estado, j) else "En el plantel no hay nadie mejor: ficha a un líder o fórmalo.")
    if viejo is j:
        return "Ya lleva la cinta. Si lo dejas, nadie se entera y nadie se enoja."
    if r['gratis']:
        quien = f"{_apellido(viejo)} la tenía prestada y la devuelve sin drama" if viejo is not None else "La cinta no es de nadie"
        cuenta = f"{quien}. {_apellido(j)}: moral +{r['nuevo']}."
    else:
        cuenta = f"{_apellido(viejo)} la entrega con moral {r['pierde']}."
        cuenta += f" {_apellido(j)}: moral +{r['nuevo']}." if r['nuevo'] else f" {_apellido(j)} no gana nada."
    if r['plantel']:
        cuenta += f" El plantel: moral {r['plantel']:+d}."
    if r['pronto']:
        cuenta += f" Cambiaste hace menos de {K.DIAS_ENTRE_CAMBIOS} días y el vestuario ya se marea."
    return la_talla(estado, j) + cuenta


def _carta(screen, estado: dict, j: Any, r: pygame.Rect, elegida: bool, encima: bool, hoy: bool) -> None:
    equipo = estado['mi_equipo']
    pygame.draw.rect(screen, M.PAPEL, r)
    foto = pygame.Rect(r.x, r.y, r.width, 146)
    pygame.draw.rect(screen, M.TONO, foto)
    M.trama(screen, foto, [(foto.width, 0), (foto.width, foto.height), (0, foto.height)], 8, 1.3, (120, 120, 120))
    cara = personajes.busto(j, equipo.nombre, foto.height - 6, personajes.salto_guardado(estado, j), camiseta=personajes.tela(equipo))
    antes = screen.get_clip()
    screen.set_clip(foto.clip(antes))
    screen.blit(cara, cara.get_rect(midbottom=foto.midbottom))
    screen.set_clip(antes)
    if hoy:
        M.etiqueta(screen, "La lleva hoy", (r.x + 6, r.y + 6), 14, M.ROJO)
    placa = pygame.Rect(r.x, foto.bottom, r.width, 32)
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, placa)
    M.texto(screen, j.nombre_corto, placa.center, 20, 'negrita', M.PAPEL, 'center', r.width - 12, 14)
    x, ancho = r.x + 10, r.width - 20
    M.texto(screen, f"{PS.puesto_de(j)}, media {j.overall}, {j.edad} años", (x, placa.bottom + 16), 16, ancla='midleft', ancho=ancho, minimo=14)
    v = K.liderazgo(j)
    rango = K.rango(j)
    if rango == K.ALPHA:
        M.etiqueta(screen, K.RANGO[rango], (x, placa.bottom + 37), 18, M.ROJO)
    else:
        M.texto(screen, K.RANGO[rango], (x, placa.bottom + 50), 20 if rango else 17, 'negrita', M.TINTA if rango else M.GRIS, 'midleft', ancho - 54, 14)
    M.texto(screen, v, (r.right - 10, placa.bottom + 50), 40, 'titulo', ancla='midright')
    M.barra(screen, (x, placa.bottom + 74, ancho, 8), v, 100)
    from alpha_football.ui.ficha_jugador import texto_rasgo
    M.texto(screen, f"Rasgo: {texto_rasgo(j) or 'ninguno'}", (x, placa.bottom + 100), 15, ancla='midleft', ancho=ancho, minimo=14)
    if K.falta(estado, j):
        M.texto(screen, "Corto para este club", (x, placa.bottom + 121), 15, 'negrita', M.ROJO, 'midleft', ancho, 14)
    else:
        M.texto(screen, f"Carácter: {PERSONALIDAD_TXT.get(j.personalidad, 'normal')}", (x, placa.bottom + 121), 15, ancla='midleft', ancho=ancho, minimo=14)
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, r, 5 if elegida or encima else 3)


def dibujar(screen, estado: dict, mouse_pos) -> None:
    v = estado.get('capitan_ventana')
    if v is None:
        return
    js, hoy = lista(estado), K.de(estado['mi_equipo'])
    j = next((x for x in js if x.id == v['sel']), js[0])
    M.ventana(screen, R_VENTANA, "¿Quién lleva la cinta?")
    from alpha_football import crecimiento
    pide = K.pedido(estado)
    M.texto(screen, f"Club {crecimiento.nombre_escalon(crecimiento.escalon(estado['mi_equipo'])).lower()}: " + (f"el plantel espera un {K.RANGO[pide]} o más" if pide else "el plantel sigue a cualquiera"),
            (R_VENTANA.right - 18, R_VENTANA.y + 24), 18, 'negrita', M.PAPEL, 'midright', 600, 14)
    for i, x in enumerate(js):
        r = rect_carta(i, len(js))
        navegacion.registrar(r, x.nombre_corto)
        _carta(screen, estado, x, r, x is j, r.collidepoint(mouse_pos), x is hoy)
    ancho = (R_VENTANA.width - 36 - 24) // 2
    y = _Y + ALTO_CARTA + 14
    for i, (titulo, t) in enumerate((("Qué aporta", aporta(estado, j)), ("Qué pasa si sigue" if j is hoy else "Qué pasa al dársela", pierde(estado, j)))):
        x = R_VENTANA.x + 18 + i * (ancho + 24)
        M.texto(screen, titulo, (x, y + 12), 26, 'titulo', ancla='midleft')
        for k, linea in enumerate(M.lineas(t, ancho, 18, maximo=4)):
            M.texto(screen, linea, (x, y + 30 + k * 23), 18)
    M.texto(screen, "Flechas y Enter para elegir. Los números también valen.", (R_VENTANA.x + 18, R_CERRAR.centery), 16, color=M.GRIS,
            ancla='midleft', ancho=R_CERRAR.x - R_VENTANA.x - 34, minimo=14)
    M.boton(screen, R_CERRAR, "CERRAR (Esc)", R_CERRAR.collidepoint(mouse_pos), px=18)
    M.boton(screen, R_CONFIRMAR, "QUE SIGA ÉL" if j is hoy else "DARLE LA CINTA", R_CONFIRMAR.collidepoint(mouse_pos), principal=True)
