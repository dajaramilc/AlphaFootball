# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Explicaciones al pasar por encima
Cada cuadro, las pantallas llaman a `registrar(rect, clave)` sobre los datos que dibujan. Con el ratón o el foco
quieto 0,6 s sobre uno, sale una frase de qué es y cómo mejorarlo. main.py la dibuja al final del cuadro.
Preferencia 'explicaciones' (encendida).
"""
from __future__ import annotations

import logging

import pygame

from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

ESPERA_MS = 600
ANCHO = 360
TEXTOS = {
    'media': ("Media", "Lo bueno que es hoy, de 1 a 99. Sube jugando, entrenando y con cursos; con los años, baja."),
    'potencial': ("Potencial", "El techo de su media: de ahí no pasa. Los jóvenes con minutos y entrenamiento son "
                               "los que se le acercan."),
    'moral': ("Moral", "Cuánto quiere estar aquí. Sube jugando, ganando y cobrando lo justo; en el banco se pudre "
                       "y acaba pidiendo salir."),
    'forma': ("Forma", "Sale de sus notas y de su moral. Flecha arriba: juega mejor y progresa rápido. Abajo: juega peor y se estanca."),
    'energia': ("Energía", "La gasolina. Con menos de 70 rinde menos y con menos de 55 está fundido. Descansa "
                           "rotando y entrenando suave."),
    'confianza': ("Confianza", "Cuánto te aguanta la directiva. Sube ganando y cumpliendo objetivos; si toca fondo, "
                               "te vas a la calle."),
    'calificacion_dt': ("Calificación del DT", "Tu fama como entrenador. Mejora con resultados y títulos, y trae "
                                               "ofertas de clubes más grandes."),
    'presupuesto': ("Presupuesto", "Lo que hay para fichar y pagar. Crece con ventas, premios, taquilla y "
                                   "patrocinios; los sueldos se lo comen."),
    'puesto': ("Puesto", "Donde mejor rinde. Fuera de ahí pierde nivel; puede aprender otro "
                         "con un curso o, si queda cerca del suyo, jugando mucho ahí."),
    'rasgo': ("Rasgo", "Una maña que le cambia el juego. Se puede enseñar uno con un curso especial en Plantilla, "
                       "Entrenamiento."),
    'capitan': ("Capitán", "El de la cinta. Los líderes van de Líder 1 a Líder ALPHA: cuanto más alto, más rinden sus compañeros y mejor el ánimo. "
                           "Un club grande pide uno alto; si queda corto (en rojo), el plantel se desanima."),
    'gastar': ("Puedes gastar hoy", "Lo que puedes soltar sin quedar bajo el saldo mínimo, ni hoy ni al cierre. Si no "
                                    "cabe otro sueldo, es cero."),
    'sueldo_libre': ("Libre para sueldos", "El tope que pone la directiva menos lo que ya pagas al año. Si sale en rojo, "
                                           "vende o no renueves."),
    'tope_salarial': ("Tope salarial", "Lo máximo que puedes pagar en sueldos al año. Pasarlo al cierre cuesta el "
                                       "objetivo y una temporada sin fichar."),
    'saldo_minimo': ("Saldo mínimo", "La plata que debe quedar en caja al cerrar. Menos que eso es objetivo fallado."),
    'proyeccion': ("Al cierre", "La caja que tendrás si todo sigue igual: patrocinios, taquilla y camisetas menos "
                                "sueldos y deudas."),
    'valor_club': ("Valor del club", "Lo que valen tus jugadores, la caja y las camisetas. Es para presumir: no se gasta."),
    'espaldarazo': ("Espaldarazo", "Un adelanto de la directiva a cambio de una meta más alta. Se devuelve al cierre."),
    'popularidad': ("Popularidad", "Cuánto venden tus camisetas, de 0 a 100. Sube al ir mejor de lo esperado."),
    'reputacion': ("Reputación comercial", "Lo que confían las marcas en ti. Sube al cumplir sus objetivos y trae "
                                           "mejores ofertas."),
    'clausula': ("Cláusula", "Lo que debe pagar otro club para llevárselo sin pedirte permiso."),
}

_zonas: list = []                                    # [(rect, clave)] del cuadro en curso
_quieto = {'clave': None, 'punto': (0, 0), 't0': 0}
_pref = None


def registrar(rect, clave: str) -> None:
    if clave in TEXTOS:
        _zonas.append((pygame.Rect(rect), clave))


def limpiar() -> None:
    """Una ventana tapa lo dibujado hasta ahora (lo llama navegacion.modal)."""
    _zonas.clear()


def activas(estado: dict) -> bool:
    global _pref
    if 'explicaciones' in estado:
        return bool(estado['explicaciones'])
    if _pref is None:
        from alpha_football.audio import cargar_preferencias
        _pref = bool(cargar_preferencias().get('explicaciones', True))
    return _pref


def _bajo(punto):
    return next(((r, c) for r, c in reversed(_zonas) if r.collidepoint(punto)), None)


def _senalado(estado: dict) -> tuple:
    """(punto, (rect, clave)) de lo que señala el ratón o, si se navega con teclas, el foco."""
    if navegacion.activa(estado):
        b = navegacion.enfocado()
        if b is None:
            return (0, 0), None
        return b['rect'].center, _bajo(b['rect'].center)
    punto = pygame.mouse.get_pos()
    return punto, _bajo(punto)


def dibujar(screen, estado: dict, ahora: int | None = None) -> str | None:
    """Fin del cuadro: dibuja la explicación si toca (devuelve su clave) y olvida las zonas."""
    try:
        ahora = pygame.time.get_ticks() if ahora is None else ahora
        punto, zona = _senalado(estado) if activas(estado) and not estado.get('ayuda_abierta') else ((0, 0), None)
        clave = zona[1] if zona else None
        movido = abs(punto[0] - _quieto['punto'][0]) + abs(punto[1] - _quieto['punto'][1]) > 3
        if clave != _quieto['clave'] or movido:
            _quieto.update(clave=clave, punto=punto, t0=ahora)
        if clave is None or ahora - _quieto['t0'] < ESPERA_MS:
            return None
        _cartel(screen, zona[0], *TEXTOS[clave])
        return clave
    except Exception as e:
        logger.error(f"No se pudo dibujar la explicación: {e}")
        return None
    finally:
        _zonas.clear()


def _cartel(screen, sobre: pygame.Rect, titulo: str, texto: str) -> None:
    lineas = M.lineas(texto, ANCHO - 28, 17)
    r = pygame.Rect(0, 0, ANCHO, 46 + 21 * len(lineas))
    r.midtop = (sobre.centerx, sobre.bottom + 8)
    if r.bottom > 694:
        r.bottom = sobre.top - 8
    r.clamp_ip((8, 8, 1264, 686))
    pygame.draw.rect(screen, M.PAPEL, r.inflate(6, 6))
    pygame.draw.rect(screen, M.TINTA, r)
    M.texto(screen, titulo, (r.x + 14, r.y + 20), 26, 'titulo', M.PAPEL, 'midleft', ANCHO - 28)
    for n, linea in enumerate(lineas):
        M.texto(screen, linea, (r.x + 14, r.y + 38 + n * 21), 17, color=M.PAPEL)
