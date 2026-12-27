# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Los diarios que cubren al club. Solo datos: quiénes son, de qué preguntan y qué les gusta oír.
A cada rueda van tres (prensa_efectos los sortea) y cada uno manda a uno de sus tres periodistas.

- estilo: a cuál de las tres portadas se parece la suya ('serio', 'sensacionalista' o 'aficion').
- gustan / molestan: tonos de respuesta que suben o bajan su trato contigo. Evadir les molesta a todos.
- periodistas: el orden importa, su cara está en ui/prensa_gente.py con el mismo número.
"""
from __future__ import annotations

MEDIOS = {
    'serio': {
        'nombre': "El Cuaderno Táctico", 'lema': "Análisis, pizarra y café frío", 'estilo': 'serio',
        'tema': "la táctica", 'caracter': "Pregunta por el plan de juego y no perdona los gritos",
        'gustan': ('diplomatico', 'humilde', 'elogioso'), 'molestan': ('agresivo',),
        'periodistas': ("Amalia Renglones", "Tadeo Pizarra", "Inés Compás")},
    'sensacionalista': {
        'nombre': "¡Bombazo Deportivo!", 'lema': "Si no pasó, casi pasa", 'estilo': 'sensacionalista',
        'tema': "el chisme", 'caracter': "Busca pelea: con frases suaves no vende",
        'gustan': ('provocador', 'agresivo', 'ironico'), 'molestan': ('humilde',),
        'periodistas': ("Rufino Alarma", "Casandra Rumor", "Maikol Primicia")},
    'aficion': {
        'nombre': "La Voz del Tablón", 'lema': "Escrito desde la grada, con la garganta", 'estilo': 'aficion',
        'tema': "la hinchada", 'caracter': "Habla por la gente y no traga frases hechas",
        'gustan': ('motivador', 'elogioso', 'ironico'), 'molestan': ('diplomatico',),
        'periodistas': ("Marisol Bombo", "Chucho Bandera", "Nando Garganta")},
    'economia': {
        'nombre': "La Caja del Gol", 'lema': "El fútbol también se suma", 'estilo': 'serio',
        'tema': "el dinero", 'caracter': "Cuida cada moneda y desconfía del que promete de más",
        'gustan': ('diplomatico', 'humilde', 'ironico'), 'molestan': ('provocador',),
        'periodistas': ("Prudencia Saldo", "Ernesto Factura", "Olga Centavo")},
    'cantera': {
        'nombre': "El Semillero", 'lema': "Hoy suplentes, mañana figuras", 'estilo': 'aficion',
        'tema': "los juveniles", 'caracter': "Quiere oír que confías en los pelados",
        'gustan': ('motivador', 'elogioso', 'humilde'), 'molestan': ('ironico',),
        'periodistas': ("Benjamín Brote", "Alba Potrero", "Don Lucho Vivero")},
    'datos': {
        'nombre': "La Planilla", 'lema': "Los números no hinchan por nadie", 'estilo': 'serio',
        'tema': "los números", 'caracter': "Pide respuestas concretas: las arengas le suenan a humo",
        'gustan': ('humilde', 'ironico', 'diplomatico'), 'molestan': ('motivador',),
        'periodistas': ("Decio Promedio", "Violeta Decimal", "Iker Porcentaje")},
    'historia': {
        'nombre': "Memorias del Césped", 'lema': "Todo gol tiene un abuelo", 'estilo': 'serio',
        'tema': "la historia", 'caracter': "Respeta a los grandes de antes y no aguanta burlas",
        'gustan': ('elogioso', 'diplomatico', 'motivador'), 'molestan': ('ironico',),
        'periodistas': ("Anselmo Añejo", "Leonor Vitrina", "Rosendo Archivo")},
    'humor': {
        'nombre': "El Caño", 'lema': "Noticias por entre las piernas", 'estilo': 'sensacionalista',
        'tema': "la risa", 'caracter': "Si lo haces reír, te quiere. Los discursos lo aburren",
        'gustan': ('ironico', 'provocador', 'motivador'), 'molestan': ('diplomatico',),
        'periodistas': ("Pepe Gambeta", "Lola Carcajada", "Kike Rabona")},
    'mundo': {
        'nombre': "Corresponsal 90", 'lema': "Su club, visto desde lejos", 'estilo': 'sensacionalista',
        'tema': "el fútbol del mundo", 'caracter': "Quiere una frase grande que se entienda en cualquier país",
        'gustan': ('provocador', 'elogioso', 'motivador'), 'molestan': ('agresivo',),
        'periodistas': ("Greta Escala", "Kenji Maleta", "Oumar Pasaporte")},
}
POR_RUEDA = 3
