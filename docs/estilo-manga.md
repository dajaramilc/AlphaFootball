# Estilo Manga: cómo hacer una pantalla

Negro, blanco y rojo. La base está en `alpha_football/ui/manga.py` (se importa como `M`); `theme.py` solo conserva las funciones viejas (`draw_panel`, `draw_button`, `draw_text`, `draw_gradient_bg`) con la misma firma y el aspecto nuevo. En pantallas nuevas usa `M`.

**Colores.** `M.TINTA` y `M.PAPEL` para casi todo, `M.TONO` para viñetas de apoyo, `M.GRIS` para texto secundario sobre papel y `M.GRIS_CLARO` sobre tinta. `M.ROJO` se gasta en tres cosas: la acción principal, el foco y lo que va mal. No metas otros colores: los de los clubes viven solo en las camisetas (`personajes.py`).

**Armar la pantalla**

1. Fondo: `draw_gradient_bg(screen)` (o `M.papel`).
2. Arriba, si es una sección de la carrera: `M.barra_nav(screen, 'oficina', mouse_pos, correos, cuentas)`; al hacer clic, `M.seccion_en(pos)` y `M.ir_a_seccion(estado, clave, 'mi_screen')`. Si se entra a trabajar y se sale, una cabecera negra con el título en `M.tira` (como Dirección).
3. Cajas: `M.vineta(screen, rect, fondo, corte=…, con_trama=True)`. Una sola viñeta grande por pantalla; las demás, apoyo. `M.trama` y `M.velocidad` van detrás de figuras, nunca detrás de un texto.
4. Textos: `M.texto(screen, t, pos, px, estilo, color, ancla, ancho)`. Pasa siempre `ancho` si el texto viene de datos: baja la letra y recorta con «…». Estilos: `'texto'`, `'negrita'` y `'titulo'` (Teko, desde 24 px). Mínimo 14 px. Varias líneas: `M.lineas`, `M.lineas_que_caben`, `M.parrafo`.
5. Piezas: `M.boton` (`principal=True` es el rojo: uno por pantalla; `marcado=True`, el elegido de un grupo; `activo=False`, apagado), `M.pestanas`, `M.tabla`, `M.fila`, `M.barra`, `M.deslizador`, `M.campo`, `M.etiqueta`, `M.punto` (pendientes), `M.ventana` (velo, título y bloqueo del foco) y `M.aviso`.

**Teclado y control.** `M.boton`, `M.pestanas`, `M.campo` y `M.barra_nav` se registran solos en `navegacion`. Si dibujas algo pulsable a mano, llama a `navegacion.registrar(rect, texto)`. Deja los rects como constantes o funciones del módulo: la ayuda (`ayuda.py`) y las pruebas los usan.

**Personajes.** `personajes.figura(equipo)` da el jugador; `personajes.busto(j, club, alto, personajes.salto(estado, j, equipos_de_la_liga))`, su dibujo. Qué cara lleva cada uno lo decide `aspecto.py`: los que tienen ficha (`data/aspectos.py`, media mayor de 75) se parecen al futbolista real y no cambian; los demás salen de un set genérico y entre las figuras de una liga no repiten peinado. La mirada, la boca y la mandíbula también son de cada uno (`GESTOS`) y desde los 33 años salen arrugas. `aspecto.origen(j)` dice de dónde salió la cara (nunca en pantalla: lleva el nombre real).

**60 cuadros por segundo.** Lo caro se dibuja una vez con `M.capa(clave, crear)`; la clave lleva todo lo que cambia el dibujo. `M.texto` ya guarda sus imágenes; evita `get_font().render()` en cada cuadro.

**Antes de entregar.** Saca una captura a 1280 × 720 con nombres largos: nada bajo y = 696 (ahí va la barra de atajos), nada recortado sin «…». Pruebas de la base: `tests/test_manga.py`.
