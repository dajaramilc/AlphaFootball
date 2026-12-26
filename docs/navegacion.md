# Jugar con teclado o con control

## Botones

El juego mira qué control conectaste y dibuja sus botones en vez de las teclas: en los botones de la pantalla, la
barra inferior, las ayudas y los avisos. Al tocar el teclado o mover el ratón vuelven las teclas. Si no acierta,
**Opciones › Botones del control** deja elegir Xbox o PlayStation.

| Xbox | PlayStation | Hace | Tecla |
|:---:|:---:|---|---|
| Cruceta, palanca izquierda | Igual | Mover el foco (mantener = repite) | Flechas |
| A | ✕ | Elegir | Enter |
| B | ○ | Volver o cerrar el diálogo | Esc |
| X, Y, RT | □, △, R2 | Los atajos principales de la pantalla | Según la pantalla |
| LT mantenido + botón | L2 mantenido + botón | Los demás atajos; la barra los enseña mientras lo mantienes | Según la pantalla |
| LB RB | L1 R1 | Pestaña anterior / siguiente | Tab |
| Palanca derecha | Igual | Desplazar listas y textos | Rueda, RePág / AvPág |
| LT, RT | L2, R2 | Página, donde la pantalla no los usa para otra cosa | RePág / AvPág |
| L3 | L3, panel táctil | Ayuda | H |
| R3 | R3 | Ir a cualquier parte | K |
| Menú | Options | Opciones (en carrera) | O |
| Vista | Share | Correo (en carrera) | M |

**En el partido**

| Xbox | PlayStation | Hace |
|:---:|:---:|---|
| X | □ | Velocidad |
| Y | △ | Táctica |
| RT | R2 | Mirar al rival |
| Menú | Options | Pausa |
| LB RB | L1 R1 | Mentalidad, más atrás o más adelante |
| LT + X, LT + Y | L2 + □, L2 + △ | Primer y segundo consejo del segundo entrenador |
| LT + A | L2 + ✕ | El cambio que pide |

La ficha del jugador está siempre en Y (△). La última página de la ayuda trae todos los botones de la pantalla.

Con teclado, los atajos de siempre siguen. Cambia una cosa: en las pantallas con foco por dirección las
flechas mueven el foco; si no hay nada en esa dirección, llegan a la pantalla como antes (mes, desplazamiento).
**Espacio** pulsa el botón rojo de la pantalla desde cualquier parte. No hace nada si hay dos rojos, si estás escribiendo
o si la pantalla compromete algo (contratos, ofertas, despidos, historias). **K** abre el salto rápido. En el hub, **1 a 5**
cambian de sección, **E** abre el equipo, **P** la plantilla y **S** guarda en la casilla que estás jugando.
El mouse, al moverse, oculta el foco y Enter vuelve a hacer lo de antes.

## Cómo está hecho

El sonido de moverse, elegir, entrar y volver lo pone `alpha_football/sonidos.py` con lo que registran los
botones: una pantalla nueva no tiene que pedirlo.

`alpha_football/mando.py` traduce el control a teclas, `ui/navegacion.py` mueve el foco sobre los botones
que se dibujan y `ui/teclado_virtual.py` es el teclado en pantalla.
`ui/botones_mando.py` reparte los atajos de `ui/atajos.py` entre los botones y cambia los nombres de teclas por su dibujo
en cualquier texto: un atajo nuevo solo hay que anotarlo en `atajos.py` y ponerlo en el botón como «VENDER (T)». Un botón nuevo hecho con `draw_button`
ya entra; uno dibujado a mano necesita `navegacion.registrar(rect)`. Una pantalla con foco propio llama a
`navegacion.propio()` y un diálogo a `navegacion.modal()`.

En una lista, `navegacion.fila(..., der=rect)` dice a qué botón lleva → (en el correo, a la decisión o al botón del
mensaje). Las teclas dibujadas de la barra y de los botones salen de `ui/teclas.py`.

## Pantallas

«Dirección» = foco por flechas sobre los botones. «Propio» = el foco que ya tenía.

| Pantalla | Foco | A qué se llega | Qué falta |
|---|---|---|---|
| menu | Propio; alta del DT por dirección | Menú (la opción señalada cambia el color y el dibujo del lado), país, división, club, amistoso, Copa Alpha, Retos, cargar, DT; O / Start abre Opciones | — |
| menu (crear mi club) | Dirección | Desde división (flecha abajo o C) y desde elegir club: historia, nombre (Tab pasa de campo), escudo y uniforme, plaza, rivales, números y fundar; S sorprende, F funda ya, LB RB cambian de paso | El nombre pide teclado (en pantalla con el control) |
| torneo_libre_screen | Dirección | Portada (plantillas listas, tus torneos en carteles; la rueda los pasa), crear (nombre, color, trofeo, formato, equipos, reglas, sorteo; las migas vuelven a un paso hecho), elegir tu club, jugar y simular, celebración (Enter la adelanta), tabla, cuadro, resultados, goleadores, palmarés | Buscar o escribir el nombre pide teclado (en pantalla con el control) |
| retos_screen | Dirección (la tanda, propio) | Portada con el protagonista (el foco o la rueda sobre los 14 tomos lo cambia; Enter en el elegido abre su página), JUGAR directo, filtros, página del reto, once de oferta, tanda de penales, final con medallas; el partido usa prepartido y en vivo | ESC en la tanda la abandona sin anotarla |
| league_screen | Dirección (en cada sección arranca en la tarjeta que manda: Formación, Noticias, Negociar o Resumen) | Barra, correo, tarjetas de Dirección, Oficina, Negociaciones y Finanzas, pestañas y tarjetas de noticias, VER COPA, historial, jugar, +1 día, jornadas, salir. Tab / LB RB cambian de pestaña | — |
| match_screen | Dirección | Pausa (P), velocidad (V), táctica (T), rival (R), mentalidad, charla del descanso, tanda de penales, cambio por lesión, postpartido | El volumen |
| copa_screen | Propio | Pestañas, fechas, selector de copa (C) | — |
| career_screen | Propio | Historial, logros (L: secciones con ← →), rivales (R), el libro de historias (B) y la ficha del último premiado (V) | — |
| rivales_screen | Propio | Lista de rivales, las dos figuras (V, la del rival), volver | — |
| momento_screen | Propio | Enter o clic: siguiente acto; Esc: saltar | — |
| momentos_screen | Dirección | Las fotos de tus momentos, volver a verlo, su ficha (V), volver | — |
| album_screen | Dirección | Leyendas, jugadores (V, ficha de hoy), por temporada, años, su historia, volver | — |
| tecnico_screen | Dirección | Rasgos y sus opciones, al azar (A), guardar (G), volver | — |
| team_screen | Dirección | Jugadores, banco, reservas, ficha (V), comparar (X), formación, estilo, mentalidad, órdenes (P: 1 a 5 plan, papeles, marca, balón parado y zonas), capitán (C: tarjetas de los candidatos, flechas, Enter o su número; Esc cierra), auto, confirmar, cancelar | — |
| options_screen | Dirección | Volumen, pantalla completa, importar música y sus resultados, playlist, guardar, volver | — |
| prepartido_screen | Propio; conferencia por dirección | Jugar, simular, dirección, rival, volver, prensa, charla de vestuario | — |
| ofertas_screen | Dirección | Ofertas, ficha (V), aceptar, rechazar, contraofertar, monto, joyas sin oferta, volver | — |
| stats_screen | Dirección | Pestañas (Tab / LB RB), liga / mi equipo, lista (Enter o V, ficha), volver | — |
| save_slots_screen | Dirección | Slots, volver, salir al menú, borrar (Supr) | — |
| resumen_temporada_screen | Propio | Empezar temporada | — |
| edit_screen | Dirección | Secciones, listas, campos (con teclado en pantalla), desplegables, archivo | Recorrer listas largas es fila a fila |
| promo_releg_screen | Propio | Continuar | — |
| otras_ligas_screen | Propio | País, división, copas (C), volver | — |
| plantilla_screen | Dirección | Lista, columnas, orden, ficha, préstamos, liberar, dorsal (N), capitán (B) | — |
| crecimiento_screen (El club) | Dirección | Pestañas Los pilares, La historia y Tu liga (Tab / LB RB), los cinco pilares, el botón que lleva a mejorar el elegido (Enter), volver | — |
| cantera_screen | Dirección | Pestañas (Tab / LB RB), cartas, subir, plan (P), prestar (T), contrato (C), liberar, decidir (D, y 1 2 3 adentro), partido en viñetas (V), volver | — |
| ciudad_screen | Propio | Las 10 instalaciones (flechas, Tab / LB RB); a la derecha del todo, los botones de la ficha (↑ ↓, Enter): especialidad (X), encargado (E), informe del rival (I), construir (Enter / C) y suceso (S). Ventanas: ← → o ↑ ↓, Enter, Esc. La inauguración se salta con cualquier tecla; volver | — |
| calendario_screen | Dirección | Días (simular hasta ahí), meses, volver | — |
| buscador_screen | Dirección | Nombre, filtros, en oferta, orden, resultados, fichar, préstamo, favorito | — |
| favoritos_screen | Dirección | Buscar, tablero de tarjetas (↑ ↓ de a tres), propuestas (foto = ficha, seguir), fichar, préstamo, ficha, quitar | — |
| historial_pases_screen | Dirección | Pestañas, filtros, columnas, los tres más caros, pases (↑ ↓; Enter abre la ficha), volver | — |
| ojeador_screen | Propio | Fichar, ficha (V), favorito (F), volver; sin informes, las líneas flojas | — |
| objetivos_screen | Propio | Reglas (I), volver | — |
| correo_screen | Dirección | Mensajes; → va a la decisión o al botón rojo; al volver de otra pantalla sigues en el mismo mensaje; V ficha; texto largo, borrar | — |
| notificaciones_screen | Dirección | Lo más urgente, los demás papeles, los dos sobres, volver; V ficha | — |
| noticias_screen | Propio | Lista, ficha, botón de la noticia, favorito | — |
| despido_screen | Propio | Elegir club | — |
| finanzas_screen | Dirección | Rescate (P: pagar todo), espaldarazo, historial, volver | — |
| patrocinios_screen | Dirección | Espacios, ofertas, firmar, prima, negociar, rescindir | — |
| negociacion_screen | Propio | Ofertar, cláusula, montos (se escriben), contrato, ficha (V), favorito, volver | — |
| contrato_dt_screen | Propio | Ofertas, aceptar, rechazar (R), volver | — |
| veredicto_screen | Propio | Continuar | — |
| historia_screen | Propio | Leer los globos (A), elegir decisión (cruceta y A, o 1 2 3), saltar el diálogo y volver (B) | — |
| libro_screen | Propio | Elegir historia (↑ ↓), pasar hoja (← →), volver | — |
| economia_screen | Dirección | Las tres economías, aceptar, volver | — |
| estadio_screen | Dirección | El estadio en 3D, renombrar (R), volver | — |
| copa_nacional_screen | Dirección | Países, cuadro, mi país (P), volver | — |
| gala_balon_screen | Propio | Continuar | — |
| ofertas_dt_screen | Propio | ↑ ↓ oferta, ← → aceptar / rechazar / volver, V ficha del mejor | — |

No se ha probado con un control físico: las pruebas simulan los eventos
(`tests/test_control_mando.py`, `tests/test_control_pantallas.py`).
