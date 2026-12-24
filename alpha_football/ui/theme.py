# -*- coding: utf-8 -*-
"""
Módulo de Tema y Estilos Visuales para Alpha Football.
Paleta, tamaños de letra y las cuatro piezas que usan todas las pantallas (fondo, panel, botón y texto).
El dibujo de verdad vive en alpha_football/ui/manga.py.
"""

import pygame
import logging

from alpha_football.ui import manga as M

# Configuración básica del logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
logger = logging.getLogger(__name__)

# Dimensiones fijas de la pantalla según contrato
SCREEN_W = 1280
SCREEN_H = 720

# ╔══════════════════════════════════════════════════════════════════════════╗
# ║  EDITA AQUÍ EL LOOK DEL JUEGO (un solo lugar)                              ║
# ║  Cambia colores y tamaños de fuente aquí y se reflejan en TODAS las        ║
# ║  pantallas, sin tener que buscar por el resto del código.                  ║
# ╚══════════════════════════════════════════════════════════════════════════╝

# Tamaños de fuente en píxeles por etiqueta ('sm','md','lg','xl'). Súbelos/bájalos
# para agrandar o achicar TODOS los textos del juego de una sola vez.
FONT_SIZES = {
    'xs': 15,      # v0.4.25.0: titulares largos de noticias y listas apretadas
    'sm': 18,
    'md': 24,
    'lg': 32,
    'xl': 48,
}
TITULOS = ('lg', 'xl')           # estos van con la letra de títulos (Teko)
# Botones que son LA acción de la pantalla: en rojo
ROJOS = ('CONTINUAR', 'CONFIRMAR', 'REANUDAR', 'EMPEZAR', 'FIRMAR', 'ENTENDIDO', 'JUGAR', 'ENVIAR', 'GUARDAR Y')

# Paleta manga: tinta, papel y rojo. Los nombres son PAPELES, no colores (vienen del estilo anterior y los
# usan todas las pantallas): 'blanco' = texto normal, 'azul' = texto secundario, 'dorado' y 'verde' = texto
# que destaca (van en negrita), 'rojo' = malo o alerta. Para dibujar piezas nuevas: alpha_football/ui/manga.py
COLORS = {
    'bg': M.PAPEL,             # fondo; también el texto que va sobre un color fuerte
    'panel': M.PAPEL,
    'blanco': M.TINTA,
    'dorado': M.TINTA,
    'verde': M.TINTA,
    'azul': M.GRIS,
    'rojo': M.ROJO,
    'caja': M.PAPEL,           # fondo de campos, filas y casillas
    'sel': M.TONO,             # fila elegida o con el ratón encima
    'pista': M.PISTA,          # carril de una barra de progreso
    'papel': M.PAPEL,          # blanco de verdad (texto sobre rojo o sobre tinta)
}
NEGRITAS = ('dorado', 'verde', 'rojo')
# Los mismos papeles cuando el texto cae sobre algo oscuro
SOBRE_TINTA = {'azul': M.GRIS_CLARO, 'rojo': M.ROJO_CLARO, 'bg': M.PAPEL, 'panel': M.PAPEL}

# Nombres que usa la pantalla de Dirección en su versión de respaldo
BLANCO = M.PAPEL
AMARILLO = M.ROJO
GRIS_CLAR = M.GRIS
VERDE_CAMPO = M.PAPEL
VERDE_CAMPO2 = M.PAPEL

def get_font(size: str) -> pygame.font.Font:
    """La fuente de una etiqueta de FONT_SIZES ('xs', 'sm', 'md', 'lg', 'xl'): de 'lg' en adelante, la de títulos."""
    return M.fuente(FONT_SIZES.get(size, 24), 'titulo' if size in TITULOS else 'texto')


def draw_gradient_bg(screen):
    """El fondo de todas las pantallas: papel (el nombre es del estilo anterior)."""
    try:
        M.papel(screen)
    except Exception as e:
        logger.error(f"No se pudo dibujar el papel: {e}")
        screen.fill(COLORS['bg'])


def draw_panel(screen, rect):
    """Viñeta: papel con borde de tinta."""
    try:
        M.vineta(screen, rect)
    except Exception as e:
        logger.error(f"Error al dibujar panel: {e}")


def draw_button(screen, rect, text, hover, activo: bool = True, marcado: bool = False) -> pygame.Rect:
    """Botón con sus estados (manga.boton). La acción principal de la pantalla sale en rojo."""
    try:
        principal = str(text).upper().startswith(ROJOS)
        return M.boton(screen, rect, str(text), bool(hover), activo, principal, marcado)
    except Exception as e:
        logger.error(f"Error al dibujar el botón '{text}': {e}")
        return pygame.Rect(rect)


def draw_text(screen, text, pos, size='md', color='blanco', shadow=True):
    """Texto con el tamaño (FONT_SIZES) y el papel (COLORS) pedidos; sobre un fondo oscuro pasa solo a claro.
    `shadow` se conserva por las llamadas viejas: el estilo manga no lleva sombras."""
    try:
        t = str(text)
        estilo = 'titulo' if size in TITULOS else ('negrita' if color in NEGRITAS else 'texto')
        px = FONT_SIZES.get(size, 24)
        if estilo == 'titulo' and color == 'azul':      # un título nunca va en gris
            color = 'blanco'
        rgb = COLORS.get(color, COLORS['blanco'])
        s = M.imagen_texto(t, px, estilo, rgb)
        if M.es_oscuro(screen, (pos[0], pos[1], s.get_width(), s.get_height())):
            s = M.imagen_texto(t, px, estilo, SOBRE_TINTA.get(color, M.PAPEL))
        screen.blit(s, pos)
    except Exception as e:
        logger.error(f"Error al dibujar texto '{text}' en pos {pos}: {e}")
