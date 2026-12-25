# -*- coding: utf-8 -*-
"""
Piezas para escribir las historias de la carrera (historias.py las interpreta).

Textos: {j} {j2} {j3} nombres de los protagonistas, {jn} {j2n} {j3n} su apellido, {club}, {dt} (tu apellido),
{rival} y cualquier rol del elenco ({rep}, {papa}...). Escenas: 'duo:<fondo>', 'cara:<fondo>', 'solo:<fondo>',
'tierra', 'carta', 'banderin', 'caja' (ui/historia_escenas.py) o el nombre de una lámina de ui/laminas.py.
Disparadores de un capítulo (`cuando`): ya, jornada, victoria, derrota, sin_ganar, racha, clasico, gol, juega, banco,
lesion, mercado, valla, recta_final, rival, arriba, abajo. `plazo`: jornadas tras las que llega igual.
Efectos: ('moral'|'energia'|'progreso'|'forma', quien, valor) con quien j, j2, j3, plantel u otros:N;
('confianza', v) ('prensa', v) ('hinchada', v) ('plata', fracción de los ingresos de la temporada)
('fichar', rol) ('cantera',).
"""


def N(nombre: str, edad: int = 40, traje: bool = True, pos: str = '') -> dict:
    """Un personaje inventado de la historia."""
    return {'nombre': nombre, 'edad': edad, 'traje': traje, 'pos': pos}


def V(escena: str, quienes: str, cartel, *lineas) -> dict:
    """Una viñeta. `quienes`: roles que se dibujan, separados por espacio. `cartel`: texto, o (si pasó el hecho,
    si llegó por plazo). `lineas`: (rol, texto) o (rol, texto, condición)."""
    return {'escena': escena, 'quienes': quienes.split(), 'cartel': cartel, 'lineas': list(lineas)}


def R(escena: str, quienes: str, texto: str) -> tuple:
    return escena, quienes.split(), texto


def O(texto: str, detalle: str, efectos: list, resultado: tuple = None, sigue: str = None, final: str = None,
      marca: str = '', si: str = '', ramas: list = None) -> dict:
    """Una decisión. `ramas`: [(condición, {campos que cambian}), ...]; vale la primera que se cumpla ('' siempre).
    Condiciones: una marca, un hecho, 'azar:0.5' o 'acierta:a'."""
    return {'texto': texto, 'detalle': detalle, 'efectos': list(efectos), 'resultado': resultado, 'sigue': sigue,
            'final': final, 'marca': marca, 'si': si, 'ramas': ramas or []}


def C(titulo: str, cuando: str, vinetas: list, opciones: list, plazo: int = 4, defecto: int = 0) -> dict:
    return {'titulo': titulo, 'cuando': tuple(cuando.split()), 'vinetas': vinetas, 'opciones': opciones,
            'plazo': plazo, 'defecto': defecto}


def F(titulo: str, texto: str, titular: str, noticia: str, tono: str = 'bueno') -> dict:
    return {'titulo': titulo, 'texto': texto, 'titular': titular, 'noticia': noticia, 'tono': tono}
