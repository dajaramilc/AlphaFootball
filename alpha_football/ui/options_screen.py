# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de Opciones.
Lo que suena con su tocadiscos, el volumen y los ajustes de lectura, pantalla y sonidos. Agregar y quitar canciones
va en opciones_musica.py (estado['opt_view'] == 'playlist'). Todo se guarda en las preferencias.
"""
from __future__ import annotations

import logging

import pygame

from alpha_football import audio, mando, sonidos
from alpha_football.ui import botones_mando as PAD, disco, explicaciones, manga as M, navegacion, opciones_musica, teclas, volumen as V

logger = logging.getLogger(__name__)
_es_url = opciones_musica.es_url

# v3.6.0: elementos navegables con ↑/↓ (orden visual). ←/→ ajustan el volumen, Enter activa.
ITEMS_OPCIONES = ['volumen', 'efectos', 'importar', 'playlist', 'siguiente', 'pantalla', 'texto_grande', 'daltonicos', 'animaciones',
                  'explicaciones', 'sonidos', 'botones_mando', 'volver']
# columna «Ajustes»: (clave, rótulo, para qué sirve)
AJUSTES = (('pantalla', "Pantalla completa", "Ocupa todo el monitor, como los grandes."),
           ('texto_grande', "Texto grande", "La letra chica sube un par de puntos."),
           ('daltonicos', "Colores para daltónicos", "Lo rojo lleva además trama, puntos o letra."),
           ('animaciones', "Menos movimiento", "Sin temblores, parpadeos ni transiciones."),
           ('explicaciones', "Explicaciones", "Un cartel al dejar el ratón quieto sobre un dato."),
           ('sonidos', "Sonidos del juego", "Los del menú y el grito de gol de la hinchada."),
           ('botones_mando', "Botones del control", "Los que salen en pantalla."))
R_SUENA = pygame.Rect(24, 64, 736, 372)
R_VOLUMEN = pygame.Rect(24, 448, 736, 248)
R_AJUSTES = pygame.Rect(776, 64, 480, 632)
ALTO_AJUSTE = 84
FILAS_VOLUMEN = (('volumen', ''), ('efectos', 'ef_'))              # (qué se ajusta, cómo empiezan los nombres de sus rects)


def items_opciones(estado: dict) -> list:
    """v4.2.0: en carrera (no en amistoso) se suma GUARDAR PARTIDA (antes estaba en la barra del hub)."""
    if estado.get('mi_equipo') is not None and estado.get('match_mode') != 'amistoso':
        return ITEMS_OPCIONES[:-1] + ['guardar'] + ITEMS_OPCIONES[-1:]
    return list(ITEMS_OPCIONES)


def rects_opciones() -> dict:
    """v3.9.0: rects de la pantalla de opciones (los usa también la ayuda H)."""
    s, v = R_SUENA, R_VOLUMEN
    r = {
        'panel': s, 'lectura': R_AJUSTES, 'suena': s,
        'importar': pygame.Rect(s.x + 340, s.bottom - 132, 372, 54),
        'playlist': pygame.Rect(s.x + 340, s.bottom - 68, 200, 46),
        'siguiente': pygame.Rect(s.x + 552, s.bottom - 68, 160, 46),
        'volver': pygame.Rect(M.R_VOLVER),
        'guardar': pygame.Rect(M.R_VOLVER.x - 212, M.R_VOLVER.y, 200, M.R_VOLVER.height),
    }
    for i, (item, k) in enumerate(FILAS_VOLUMEN):
        y = v.y + 48 + i * 68
        r.update({item: pygame.Rect(v.x + 14, y, v.width - 28, 66), k + 'mute': pygame.Rect(v.x + 128, y + 8, 50, 50),
                  k + 'menos': pygame.Rect(v.x + 194, y + 10, 46, 46), k + 'barra': pygame.Rect(v.x + 256, y + 6, 300, 52),
                  k + 'mas': pygame.Rect(v.x + 572, y + 10, 46, 46)})
    for i, (clave, _t, _d) in enumerate(AJUSTES):
        r[clave] = pygame.Rect(R_AJUSTES.x + 3, R_AJUSTES.y + 43 + i * ALTO_AJUSTE, R_AJUSTES.width - 6, ALTO_AJUSTE - 1)
    return r


def _encendido(estado: dict, clave: str) -> bool:
    if clave == 'pantalla':
        return bool(estado.get('pantalla_completa'))
    if clave == 'animaciones':                       # el botón dice «menos movimiento»
        return not estado.get('animaciones', True)
    if clave == 'explicaciones':
        return explicaciones.activas(estado)
    if clave == 'sonidos':
        return _nivel('efectos') > 0
    if clave == 'botones_mando':
        return mando.MARCA != 'auto'
    return M.LECTURA[clave]


def _alternar(estado: dict, clave: str) -> None:
    if clave == 'pantalla':
        alternar_pantalla_completa(estado)
    elif clave == 'animaciones':
        alternar_animaciones(estado)
    elif clave == 'botones_mando':
        mando.poner_marca(mando.MARCAS[(mando.MARCAS.index(mando.MARCA) + 1) % len(mando.MARCAS)], estado)
        audio.guardar_preferencias({clave: mando.MARCA})
    else:
        nuevo = not _encendido(estado, clave)
        if clave == 'explicaciones':
            estado['explicaciones'] = nuevo
        elif clave == 'sonidos':
            sonidos.activar(nuevo)
            if nuevo and audio.EFFECTS_VOLUME <= 0:           # estaban en cero: encenderlos se tiene que oír
                audio.fijar_efectos(estado.get('last_non_zero_effects') or .5)
                audio.guardar_preferencias({'volumen_efectos': audio.EFFECTS_VOLUME})
        else:
            M.fijar_lectura(**{clave: nuevo})
        audio.guardar_preferencias({clave: nuevo})


def _nivel(cual: str) -> float:
    if cual == 'volumen':
        return audio.CURRENT_VOLUME
    return audio.EFFECTS_VOLUME if sonidos.activos() else 0.0         # apagados en Ajustes: mudos


def _fijar(cual: str, valor: float) -> None:
    valor = max(0.0, min(1.0, valor))
    if cual == 'volumen':
        audio.set_volume(valor)
        return
    audio.fijar_efectos(valor)
    if valor > 0 and not sonidos.activos():                           # subirlos los vuelve a encender
        sonidos.activar(True)


def _silenciar(estado: dict, cual: str = 'volumen') -> None:
    guardado = 'last_non_zero_volume' if cual == 'volumen' else 'last_non_zero_effects'
    if _nivel(cual) > 0.0:
        estado[guardado] = _nivel(cual)
        _fijar(cual, 0.0)
    else:
        _fijar(cual, (audio.EFFECTS_VOLUME if cual == 'efectos' else 0) or estado.get(guardado) or 0.5)
    _persistir(cual)


def _subir(delta: float, cual: str = 'volumen') -> None:
    if delta < 0 and _nivel(cual) <= 0:
        return
    _fijar(cual, _nivel(cual) + delta)
    _persistir(cual)


def _elegir(estado: dict, item: str) -> str | None:
    """Lo que hace cada cosa que se pulsa; devuelve la pantalla a la que se va, si se va."""
    arrastre = estado.pop('opt_vol_arrastre', None)        # si aún tenía el dedo en una barra, vale lo que marcaba
    if arrastre:
        _persistir(arrastre)
    if item in ('volumen', 'efectos'):                     # Enter en un volumen = silenciar
        _silenciar(estado, item)
    elif item in ('importar', 'playlist'):
        opciones_musica.abrir(estado, escribir=item == 'importar')
    elif item == 'siguiente':
        audio.next_track()
    elif item == 'volver':
        _persistir()
        return estado.get('options_return', 'menu')
    elif item == 'guardar':
        _persistir()
        return _abrir_guardar(estado)
    else:
        _alternar(estado, item)
    return None


def render(screen, estado: dict):
    """Pantalla de opciones. Retorna estado['options_return'] (def. 'menu') al salir, o None."""
    estado.setdefault('opt_url', "")
    estado.setdefault('opt_input_activo', False)
    estado.setdefault('opt_view', 'main')
    estado.setdefault('playlist_page', 0)
    mouse_pos = pygame.mouse.get_pos()
    eventos = []
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.event.post(event)
        else:
            eventos.append(event)

    if estado['opt_view'] == 'playlist':
        opciones_musica.render(screen, estado, eventos, mouse_pos, _leer_portapapeles)
        # v3.9.0: escribiendo la canción, H se escribe (no abre la ayuda)
        estado['texto_activo'] = estado['opt_view'] == 'playlist' and bool(estado['opt_input_activo'])
        return None
    estado['texto_activo'] = False

    items = items_opciones(estado)   # v4.2.0: con GUARDAR en carrera
    estado['opt_foco'] = int(estado.get('opt_foco', 0) or 0) % len(items)   # v3.6.0
    r = rects_opciones()
    pulsables = [k for k in items if k not in ('volumen', 'efectos')]
    for event in eventos:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cp = event.pos
            fila = next(((q, k) for q, k in FILAS_VOLUMEN if r[q].collidepoint(cp)), None)
            if fila:
                cual, k = fila
                if r[k + 'menos'].collidepoint(cp):
                    _subir(-.1, cual)
                elif r[k + 'mas'].collidepoint(cp):
                    _subir(.1, cual)
                elif r[k + 'barra'].collidepoint(cp):
                    estado['opt_vol_arrastre'] = cual
                    _fijar(cual, V.volumen_en(r[k + 'barra'], cp[0]))
                    _persistir(cual)
                elif r[k + 'mute'].collidepoint(cp):
                    _silenciar(estado, cual)
            else:
                item = next((k for k in pulsables if r[k].collidepoint(cp)), None)
                if item:
                    destino = _elegir(estado, item)
                    if destino or estado['opt_view'] != 'main':
                        return destino
        elif event.type == pygame.KEYDOWN:
            item = items[estado['opt_foco']]
            if navegacion.activa(estado) and event.key in navegacion.FLECHAS:
                continue                 # en el borde: el foco por dirección no tiene a dónde ir
            if event.key == pygame.K_ESCAPE:
                return _elegir(estado, 'volver')
            elif event.key in (pygame.K_UP, pygame.K_DOWN):          # v3.6.0: foco con ↑/↓
                estado['opt_foco'] = (estado['opt_foco'] + (-1 if event.key == pygame.K_UP else 1)) % len(items)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT) and item in ('volumen', 'efectos'):
                _subir(-.1 if event.key == pygame.K_LEFT else .1, item)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                destino = _elegir(estado, item)
                if destino or estado['opt_view'] != 'main':
                    return destino
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                _subir(-.1)
            elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                _subir(.1)
            elif event.key == pygame.K_m:
                _silenciar(estado)
            elif event.key == pygame.K_s and event.mod & (pygame.KMOD_SHIFT | pygame.KMOD_CTRL):
                audio.next_track()

    if estado.get('opt_vol_arrastre'):                    # el dedo sigue puesto en las barras
        cual = estado['opt_vol_arrastre']
        if pygame.mouse.get_pressed()[0]:
            _fijar(cual, V.volumen_en(r[dict(FILAS_VOLUMEN)[cual] + 'barra'], mouse_pos[0]))
        else:
            estado.pop('opt_vol_arrastre')
            _persistir(cual)

    M.papel(screen)
    en_carrera = 'guardar' in items
    M.cabecera(screen, "Opciones", mouse_pos, "Flechas mover · Enter elegir · Esc volver", estado.get('mi_equipo'),
               fin_detalle=r['guardar'].x - 12 if en_carrera else None)
    if en_carrera:   # v4.2.0
        M.boton(screen, r['guardar'], "GUARDAR PARTIDA", r['guardar'].collidepoint(mouse_pos), px=18)
    _dibujar_suena(screen, r, mouse_pos)
    _dibujar_volumen(screen, r, mouse_pos)
    _dibujar_ajustes(screen, estado, r, mouse_pos)
    if not navegacion.activa(estado):                     # v3.6.0: resaltado del elemento con foco de teclado
        item = items[estado['opt_foco']]
        pygame.draw.rect(screen, M.ROJO, r[item] if item in ('volumen', 'efectos') else r[item].inflate(8, 8), width=3)
    return None


def _dibujar_suena(screen, r: dict, mouse: tuple) -> None:
    """La viñeta negra: el disco girando sobre un corte rojo, qué suena y qué se puede hacer con la música."""
    z, t = R_SUENA, pygame.time.get_ticks() / 1000
    ruta = audio.pista_actual()
    suena = bool(ruta) and audio.CURRENT_VOLUME > 0
    pygame.draw.rect(screen, M.TINTA, z)
    M.poligono(screen, [(z.x, z.y), (z.x + 250, z.y), (z.x + 130, z.bottom - 1), (z.x, z.bottom - 1)], M.ROJO)
    M.trama(screen, (z.x, z.y, 250, z.height), [(0, z.height - 190), (190, z.height - 1), (0, z.height - 1)], 9, 1.8)
    centro = (z.x + 172, z.y + 190)
    disco.vinilo(screen, centro, 288, t, gira=suena)
    disco.brazo(screen, (centro[0] + 10, centro[1] - 8), 304, t, suena)
    x, ancho = z.x + 340, 372
    M.texto(screen, "Sonando ahora" if suena else "En silencio" if ruta else "No suena nada", (x, z.y + 36), 19, 'negrita',
            M.GRIS_CLARO, 'midleft')
    disco.ecualizador(screen, (z.right - 24 - 96, z.y + 20, 96, 34), t, 10, M.ROJO_CLARO, suena)
    titulo = audio.cancion_actual() if ruta else "Agrega tu primera canción"
    lineas, px = M.lineas_que_caben(titulo or "Música", ancho, 44, 'titulo', 2, 28)
    y = z.y + 64
    for linea in lineas:
        M.texto(screen, linea, (x, y), px, 'titulo', M.PAPEL, ancho=ancho)
        y += round(px * .95)
    M.texto(screen, _de_quien(ruta), (x, y + 10), 18, color=M.GRIS_CLARO, ancho=ancho)
    M.boton(screen, r['importar'], "AGREGAR MÚSICA", r['importar'].collidepoint(mouse), principal=True, px=24)
    M.boton(screen, r['playlist'], "VER PLAYLIST", r['playlist'].collidepoint(mouse), px=19)
    M.boton(screen, r['siguiente'], "SIGUIENTE", r['siguiente'].collidepoint(mouse), px=19)


def _de_quien(ruta: str) -> str:
    if not ruta:
        return "Busca por nombre o pega un enlace."
    if not audio.es_original(ruta):
        return "De tu música"
    artista = next((d.get('artista') for d in audio.originales() if d['ruta'] == ruta), '')
    return f"Viene con el juego, por {artista}" if artista else "Viene con el juego"


def _dibujar_volumen(screen, r: dict, mouse: tuple) -> None:
    M.vineta(screen, R_VOLUMEN)
    M.titulo_bloque(screen, R_VOLUMEN, "Volumen", "Toca o arrastra las barras", 40)
    for (cual, k), rotulo in zip(FILAS_VOLUMEN, ("Música", "Efectos")):
        volumen, mute, barra = _nivel(cual), r[k + 'mute'], r[k + 'barra']
        M.texto(screen, rotulo, (R_VOLUMEN.x + 28, barra.centery + 2), 24, 'negrita', ancla='midleft', ancho=92)
        M.boton(screen, mute, "", mute.collidepoint(mouse), registrar=False)
        navegacion.registrar(mute, 'SILENCIAR' if cual == 'volumen' else 'SILENCIAR EFECTOS')
        V.altavoz(screen, mute.center, volumen, M.PAPEL if M.es_oscuro(screen, mute) else M.TINTA, .85)
        V.boton_signo(screen, r[k + 'menos'], False, r[k + 'menos'].collidepoint(mouse), principal=cual == 'volumen')
        V.barras(screen, barra, volumen, V.nivel(V.volumen_en(barra, mouse[0])) if barra.collidepoint(mouse) else 0)
        V.boton_signo(screen, r[k + 'mas'], True, r[k + 'mas'].collidepoint(mouse))
        V.numero(screen, volumen, (R_VOLUMEN.right - 26, barra.centery + 4), 54)
    _dibujar_atajos(screen, R_VOLUMEN.x + 28, R_VOLUMEN.bottom - 32)


ATAJOS_MUSICA = ((('+', '−'), "Música"), (('Ctrl+S',), "Otra canción"), (('M',), "Silenciarla (solo aquí)"))


def _dibujar_atajos(screen, x: int, y: int) -> None:
    """Las teclas de la música, siempre a la vista."""
    pygame.draw.line(screen, M.PISTA, (x, y - 26), (R_VOLUMEN.right - 28, y - 26), 2)
    x = M.texto(screen, "Atajos", (x, y), 20, 'negrita', ancla='midleft').right + 20
    for ks, t in ATAJOS_MUSICA:
        x = teclas.pista(screen, list(ks), t, x, y, 26, 18, M.TINTA) + 24


def _dibujar_ajustes(screen, estado: dict, r: dict, mouse: tuple) -> None:
    z = R_AJUSTES
    M.vineta(screen, z)
    M.titulo_bloque(screen, z, "Ajustes", "", 40)
    for i, (clave, rotulo, ayuda) in enumerate(AJUSTES):
        q, si = r[clave], _encendido(estado, clave)
        encima = q.collidepoint(mouse)
        navegacion.registrar(q, rotulo.upper())
        if encima:
            pygame.draw.rect(screen, M.TONO, q)
        if i:
            pygame.draw.line(screen, M.PISTA, (q.x + 14, q.y), (q.right - 14, q.y), 2)
        _icono(screen, clave, (q.x + 46, q.centery), si)
        M.texto(screen, rotulo, (q.x + 90, q.centery - 13), 23, 'negrita', ancla='midleft', ancho=274)
        M.texto(screen, ayuda, (q.x + 90, q.centery + 15), 17, color=M.GRIS, ancla='midleft', ancho=290)
        if clave == 'botones_mando':
            _marca_control(screen, pygame.Rect(q.right - 118, q.centery - 17, 104, 34))
        else:
            _palanca(screen, (q.right - 88, q.centery - 17, 74, 34), si, clave)


def _marca_control(screen, q: pygame.Rect) -> None:
    """Automático, o los cuatro botones de la marca elegida."""
    M.tira(screen, q, M.PAPEL, 10, M.TINTA)
    if mando.MARCA == 'auto':
        M.texto(screen, "Automático", q.center, 17, 'negrita', M.TINTA, 'center', q.width - 20)
        return
    x = q.x + 11
    for b in 'ABXY':
        screen.blit(PAD.imagen(b, 20, mando.MARCA), (x, q.centery - 10))
        x += 21


_palancas: dict = {}          # ajuste -> dónde va la manija (0 a 1)


def _palanca(screen, rect, si: bool, clave: str) -> None:
    """El interruptor: una tira de tinta con la manija a la derecha si está encendido."""
    q = pygame.Rect(rect)
    k = _palancas.get(clave, float(si))
    k = float(si) if M.LECTURA['quieto'] or abs(si - k) < .03 else k + (si - k) * .3
    _palancas[clave] = k
    M.tira(screen, q, M.ROJO if si else M.PAPEL, 10, M.TINTA)
    M.texto(screen, "Sí" if si else "No", (q.x + 24 if si else q.right - 24, q.centery), 17, 'negrita',
            M.PAPEL if si else M.TINTA, 'center')
    M.tira(screen, (round(q.x + 4 + k * (q.width - 38)), q.y + 4, 30, q.height - 8), M.PAPEL if si else M.TINTA, 8)


def _icono(screen, clave: str, centro: tuple, si: bool) -> None:
    """El dibujito de cada ajuste sobre su ficha: en tinta si está encendido."""
    def crear():
        k, n = 4, 56
        s = pygame.Surface((n * k, n * k), pygame.SRCALPHA)
        fondo, tinta = (M.TINTA, M.PAPEL) if si else (M.TONO, M.TINTA)
        s.fill(fondo)

        def linea(*pts, ancho=4):
            for a, b in zip(pts, pts[1:]):
                pygame.draw.line(s, tinta, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), ancho * k)
            for p in pts:
                pygame.draw.circle(s, tinta, (p[0] * k, p[1] * k), ancho * k // 2)
        if clave == 'pantalla':
            for x, y, dx, dy in ((12, 16, 1, 1), (44, 16, -1, 1), (12, 40, 1, -1), (44, 40, -1, -1)):
                linea((x + 10 * dx, y), (x, y), (x, y + 8 * dy))
        elif clave == 'texto_grande':
            for t, px, x in (("A", 30, 17), ("A", 48, 37)):
                f = pygame.font.Font(M.os.path.join(M.CARPETA_FUENTES, M.ARCHIVOS['titulo']), px * k).render(t, True, tinta)
                caja = f.get_bounding_rect()
                s.blit(f, (x * k - caja.centerx, 42 * k - caja.bottom))
        elif clave == 'daltonicos':
            pygame.draw.circle(s, tinta, (28 * k, 28 * k), 17 * k)
            pygame.draw.rect(s, fondo, (28 * k, 8 * k, 24 * k, 40 * k))
            for x in range(31, 45, 5):
                for y in range(13, 45, 5):
                    if (x - 28) ** 2 + (y - 28) ** 2 < 250:
                        pygame.draw.circle(s, tinta, (x * k, y * k), 1.6 * k)
            pygame.draw.circle(s, tinta, (28 * k, 28 * k), 17 * k, 3 * k)
        elif clave == 'animaciones':
            pygame.draw.circle(s, tinta, (37 * k, 28 * k), 10 * k)
            for y, x in ((19, 17), (28, 10), (37, 17)):
                linea((x, y), (24, y), ancho=3)
        elif clave == 'botones_mando':
            pygame.draw.rect(s, tinta, (9 * k, 18 * k, 38 * k, 17 * k), border_radius=8 * k)
            for x in (15, 41):
                pygame.draw.ellipse(s, tinta, ((x - 8) * k, 22 * k, 16 * k, 21 * k))
            linea((15, 26), (23, 26), ancho=3)
            linea((19, 22), (19, 30), ancho=3)
            for x, y in ((37, 23), (37, 30), (33, 26), (41, 26)):
                pygame.draw.circle(s, fondo, (x * k, y * k), 2 * k)
            for a, b in (((15, 26), (23, 26)), ((19, 22), (19, 30))):
                pygame.draw.line(s, fondo, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), 3 * k)
        elif clave == 'explicaciones':
            pygame.draw.rect(s, tinta, (10 * k, 12 * k, 36 * k, 25 * k), border_radius=5 * k)
            pygame.draw.polygon(s, tinta, [(17 * k, 35 * k), (28 * k, 35 * k), (16 * k, 46 * k)])
            for y, w in ((20, 24), (28, 16)):
                pygame.draw.line(s, fondo, (16 * k, y * k), ((16 + w) * k, y * k), 3 * k)
        else:
            linea((22, 39), (22, 15), (42, 11), (42, 35))
            linea((22, 21), (42, 17))
            for x, y in ((17, 40), (37, 36)):
                pygame.draw.ellipse(s, tinta, ((x - 7) * k, (y - 5) * k, 14 * k, 10 * k))
        return pygame.transform.smoothscale(s, (n, n))
    s = M.capa(('ajuste', clave, si), crear)
    screen.blit(s, s.get_rect(center=centro))


def alternar_pantalla_completa(estado: dict) -> bool:
    """v4.7.0: pasa de ventana a pantalla completa (y al revés) y lo guarda en preferencias."""
    nuevo = not bool(estado.get('pantalla_completa'))
    try:
        pygame.display.toggle_fullscreen()
    except Exception as e:
        logger.error(f"No se pudo cambiar a pantalla completa: {e}")
        return bool(estado.get('pantalla_completa'))
    estado['pantalla_completa'] = nuevo
    audio.guardar_preferencias({'pantalla_completa': nuevo})
    return nuevo


def alternar_animaciones(estado: dict) -> None:
    """Enciende o apaga el corte de tinta entre pantallas y lo guarda en preferencias."""
    estado['animaciones'] = not estado.get('animaciones', True)
    M.fijar_lectura(quieto=not estado['animaciones'])
    audio.guardar_preferencias({'animaciones': estado['animaciones']})


def _abrir_guardar(estado: dict) -> str:
    """v4.2.0: GUARDAR PARTIDA desde opciones; al terminar (o con ESC) se vuelve a opciones."""
    estado['save_slots_return'] = 'options_screen'
    return 'save_slots_screen'


def _leer_portapapeles() -> str:
    """
    Lee el texto del portapapeles del sistema (para Ctrl+V). Resiliente:
    intenta primero Tkinter (fiable en Windows y en la stdlib) y cae a pygame.scrap.
    Devuelve "" si no se puede leer, sin romper la pantalla de opciones.
    """
    # Opción 1: Tkinter — disponible en la librería estándar y estable en Windows.
    try:
        import tkinter
        raiz = tkinter.Tk()
        raiz.withdraw()
        try:
            contenido = raiz.clipboard_get()
        finally:
            raiz.destroy()
        if contenido:
            return str(contenido)
    except Exception as e_tk:
        logger.debug(f"No se pudo leer el portapapeles vía Tkinter: {e_tk}")

    # Opción 2 (fallback): pygame.scrap, que puede no estar inicializado en todos los entornos.
    try:
        import pygame.scrap as scrap
        if not scrap.get_init():
            scrap.init()
        datos = scrap.get(pygame.SCRAP_TEXT)
        if datos:
            return datos.decode("utf-8", errors="ignore").replace("\x00", "")
    except Exception as e_scrap:
        logger.debug(f"No se pudo leer el portapapeles vía pygame.scrap: {e_scrap}")

    return ""


def _persistir(cual: str = 'volumen') -> None:
    """Guarda el volumen actual en las preferencias; al mover el de los efectos, suena uno de muestra."""
    if cual == 'volumen':
        audio.guardar_preferencias({"volumen": audio.CURRENT_VOLUME})
    else:
        audio.guardar_preferencias({"volumen_efectos": audio.EFFECTS_VOLUME, "sonidos": sonidos.activos()})
        sonidos.seguido('elegir', cada=150)
