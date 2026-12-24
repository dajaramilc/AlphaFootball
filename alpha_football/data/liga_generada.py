# -*- coding: utf-8 -*-
"""
Constructor común de las ligas que escribe herramientas/generar_ligas.py (Alemania, Francia, Arabia y MLS)
y del club «Otros». Cada jugador es la tupla de data/premier.py más tres datos reales:
(nombre, apellido, línea, media, rasgo, edad, puesto FIFA, potencial, nacionalidad).
"""
from __future__ import annotations

import logging

from alpha_football.models import Liga, Equipo, Jugador
from alpha_football import paises as _paises
from alpha_football import posiciones as _pos
from alpha_football.data.internacional import _atributos_exactos

logger = logging.getLogger(__name__)

SALDO_POR_ESTRELLA = 5_000_000      # como data/premier.py; la carrera lo reemplaza por el presupuesto de su liga
IDS_POR_CLUB = 200                  # deja sitio a los suplentes que agrega plantilla.expandir_liga


def construir_jugador(datos: tuple, jid: int, factor_sueldo: float = 1.0) -> Jugador:
    nombre, apellido, linea, media, rasgo, edad, codigo, potencial, pais = datos[:9]
    ataque, defensa, fisico, tecnica, mental = _atributos_exactos(media, linea)
    j = Jugador(nombre=nombre, apellido=apellido, posicion=linea, ataque=ataque, defensa=defensa, fisico=fisico,
                tecnica=tecnica, mental=mental, moral=70, rasgo=rasgo, id=jid, edad=edad,
                potencial=max(int(potencial or 0), int(media)), nacionalidad=pais)
    puesto = _pos.desde_codigo(codigo)
    if puesto:
        _pos._fijar(j, puesto)
    from alpha_football.finanzas import contrato_inicial
    j.salario, j.contrato_anios, j.clausula = contrato_inicial(j)
    j.salario = int(j.salario * factor_sueldo)
    return j


def construir_liga(tipo: str, division: int, datos: dict, id_base: int) -> Liga:
    factor = _paises.ECONOMIA.get(tipo, {}).get('factor_sueldo', 1.0)
    equipos = []
    for i, (nombre, info) in enumerate(datos.items()):
        base = id_base + i * IDS_POR_CLUB
        equipos.append(Equipo(
            nombre=nombre, ciudad=info['ciudad'], estrellas=info['estrellas'], estilo_dt=info['estilo_dt'],
            balance=int(info['estrellas'] * SALDO_POR_ESTRELLA), es_usuario=False,
            nombre_corto=info.get('corto', nombre[:14]), division=division,
            jugadores=[construir_jugador(d, base + k, factor) for k, d in enumerate(info['jugadores'])]))
    return Liga(nombre=_paises.nombre_liga(tipo, division), tipo=tipo, equipos=equipos,
                num_jornadas=_paises.num_jornadas(len(equipos)), division=division, jornada_actual=1)
