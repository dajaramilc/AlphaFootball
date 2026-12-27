# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Salto rápido (Ctrl+K, o pulsar la palanca derecha del control)
Una caja para escribir y saltar a cualquier pantalla, jugador o club. Busca sin tildes y perdona errores
pequeños. El índice se arma una vez al abrir. main.py le pasa los eventos y la dibuja (ui/capas.py).
"""
from __future__ import annotations

import heapq
import logging
import unicodedata
from bisect import bisect_left
from collections import namedtuple

import pygame

from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

MAXIMO = 8
R_VENTANA = pygame.Rect(280, 20, 720, 478)
R_CAJA = pygame.Rect(R_VENTANA.x + 18, R_VENTANA.y + 62, R_VENTANA.width - 36, 40)
# Ni en el menú, ni en el partido, ni en las pantallas de las que no se puede salir a medias
NO_SALE = {'menu', 'match_screen', 'prepartido_screen', 'despido_screen', 'veredicto_screen', 'contrato_dt_screen',
           'resumen_temporada_screen', 'promo_releg_screen', 'gala_balon_screen', 'negociacion_screen', 'edit_screen', 'retos_screen'}
TIPOS = {'pantalla': (0, "PANTALLA"), 'club': (1, "CLUB"), 'jugador': (2, "JUGADOR")}

# (texto, detalle, pantalla, cosas que se ponen en el estado)
PANTALLAS = (
    ("Inicio", "El próximo partido", 'league_screen', {'hub_tab': 'inicio'}),
    ("Dirección", "Menú de tu equipo", 'league_screen', {'hub_tab': 'direccion'}),
    ("Oficina", "Noticias, estadísticas y carrera", 'league_screen', {'hub_tab': 'oficina'}),
    ("Negociaciones", "Menú de fichajes", 'league_screen', {'hub_tab': 'negociaciones'}),
    ("Finanzas", "Menú del dinero", 'league_screen', {'hub_tab': 'finanzas'}),
    ("Formación y táctica", "Once, banco, estilo y tácticas guardadas", 'team_screen', {'team_contexto': 'carrera'}),
    ("Plantilla", "Tus jugadores", 'plantilla_screen', {'plantilla_tab': 'jugadores'}),
    ("Entrenamiento", "Semana y cursos", 'plantilla_screen', {'plantilla_tab': 'entrenamiento'}),
    ("Contratos", "Sueldos y renovaciones", 'plantilla_screen', {'plantilla_tab': 'contratos'}),
    ("Préstamos", "Cedidos y prestados", 'plantilla_screen', {'plantilla_tab': 'prestamos'}),
    ("Cantera", "Juveniles", 'cantera_screen', {}),
    ("Ciudad deportiva", "Estadio, clínica, academia, obras y encargados", 'ciudad_screen', {}),
    ("El club", "Su tamaño, los cinco pilares y su historia", 'crecimiento_screen', {}),
    ("Calendario", "Partidos día por día", 'calendario_screen', {}),
    ("Buscador de fichajes", "Negociar", 'buscador_screen', {}),
    ("En la mira", "Tratos abiertos, ofertas recibidas, enviadas y concretadas", 'mira_screen', {}),
    ("Favoritos", "Los que sigues", 'favoritos_screen', {}),
    ("Ofertas por tus jugadores", "Aceptar o rechazar", 'ofertas_screen', {}),
    ("Historial de pases", "Quién fue a dónde", 'historial_pases_screen', {}),
    ("Ojeador", "Fichajes recomendados", 'ojeador_screen', {}),
    ("Notificaciones", "Mensajes y correo del club", 'notificaciones_screen', {}),
    ("Correo", "La bandeja del club", 'correo_screen', {}),
    ("Noticias", "Titulares", 'noticias_screen', {}),
    ("Estadísticas", "Goleadores y notas", 'stats_screen', {}),
    ("Copa internacional", "Grupos y llaves", 'copa_screen', {}),
    ("Copa nacional", "Las llaves de cada país", 'copa_nacional_screen', {}),
    ("Historial de carrera", "Temporadas y títulos", 'career_screen', {}),
    ("Rivales", "Tu historial contra cada club, clásicos y enemigos", 'rivales_screen', {}),
    ("El libro de tu carrera", "Las historias que viviste, capítulo a capítulo", 'libro_screen', {}),
    ("Álbum del club", "Leyendas y jugadores que has tenido", 'album_screen', {}),
    ("Momentos", "Títulos, fichajes, debuts y despedidas en escena", 'momentos_screen', {}),
    ("Otras ligas", "Tablas y resultados", 'otras_ligas_screen', {}),
    ("Objetivos", "Lo que pide la directiva", 'objetivos_screen', {}),
    ("Ofertas para el DT", "Clubes que te quieren", 'ofertas_dt_screen', {}),
    ("Mi técnico", "La cara de tu DT", 'tecnico_screen', {}),
    ("Resumen de finanzas", "Ingresos y gastos", 'finanzas_screen', {}),
    ("Patrocinios", "Marcas y ofertas", 'patrocinios_screen', {}),
    ("Opciones", "Volumen, música y pantalla", 'options_screen', {}),
    ("Guardar o cargar partida", "Las casillas", 'save_slots_screen', {}),
)

Entrada = namedtuple('Entrada', 'tipo texto detalle dato peso palabras')


def normalizar(t: str) -> str:
    plano = unicodedata.normalize('NFD', str(t).lower())
    return ''.join(c if c.isalnum() else ' ' for c in plano if unicodedata.category(c) != 'Mn')


def _bigramas(palabra: str) -> set:
    return {palabra[i:i + 2] for i in range(len(palabra) - 1)}


def _distancia_prefijo(q: str, palabra: str, tope: int) -> int:
    """Errores entre `q` y el principio de `palabra` (cambios, faltas, sobras y letras cruzadas)."""
    palabra = palabra[:len(q) + tope]
    antes, fila = None, list(range(len(palabra) + 1))
    for i, c in enumerate(q, 1):
        nueva = [i]
        for j, d in enumerate(palabra, 1):
            costo = min(fila[j] + 1, nueva[j - 1] + 1, fila[j - 1] + (c != d))
            if antes is not None and j > 1 and c == palabra[j - 2] and q[i - 2] == d:
                costo = min(costo, antes[j - 2] + 1)
            nueva.append(costo)
        if min(nueva) > tope:
            return tope + 1
        antes, fila = fila, nueva
    return min(fila)


class Indice:
    """Todo lo que se puede buscar, con un diccionario de palabras para no recorrer 6500 nombres por tecla."""

    def __init__(self, estado: dict):
        self.entradas: list = []
        for texto, detalle, pantalla, extra in PANTALLAS:
            self.sumar('pantalla', texto, detalle, (pantalla, extra))
        try:
            self._sumar_clubes(estado)
        except Exception as e:
            logger.error(f"No se pudieron indexar los jugadores: {e}", exc_info=True)
        self.cerrar_indice()

    def _sumar_clubes(self, estado: dict) -> None:
        from alpha_football.negociacion import pool_buscador
        mi = estado.get('mi_equipo')
        clubes: dict = {}
        for j, club, _liga in [(j, mi, '') for j in mi.jugadores] + pool_buscador(estado):
            nombre = getattr(club, 'nombre', None) or "Agente libre"
            if club is not None and id(club) not in clubes:
                clubes[id(club)] = club
                self.sumar('club', nombre, "Tu club" if club is mi else _liga, club, 200 if club is mi else 0)
            self.sumar('jugador', j.nombre_completo, f"{nombre}, media {j.overall}", j, j.overall + (200 if club is mi else 0))

    def sumar(self, tipo: str, texto: str, detalle: str, dato, peso: int = 0) -> None:
        self.entradas.append(Entrada(tipo, texto, detalle, dato, peso, tuple(normalizar(texto).split())))

    def cerrar_indice(self) -> None:
        self._de: dict = {}
        for n, e in enumerate(self.entradas):
            for p in e.palabras:
                self._de.setdefault(p, []).append(n)
        self._vocabulario = sorted(self._de)
        self._con: dict = {}
        for p in self._vocabulario:
            for b in _bigramas(p):
                self._con.setdefault(b, []).append(p)
        self._cache: dict = {}
        # el orden de salida ya hecho: pantallas, clubes y jugadores; dentro, los tuyos y los mejores
        orden = sorted(range(len(self.entradas)),
                       key=lambda n: (TIPOS[self.entradas[n].tipo][0], -self.entradas[n].peso))
        self._puesto = {n: k for k, n in enumerate(orden)}

    def _palabras(self, q: str) -> dict:
        """{palabra del índice: castigo} para lo escrito: 0 empieza así, 1 lo contiene, 2 o más con errores."""
        hay = self._cache.get(q)
        if hay is not None:
            return hay
        hay = {}
        for p in self._vocabulario[bisect_left(self._vocabulario, q):]:
            if not p.startswith(q):
                break
            hay[p] = 0
        if len(q) >= 3:
            for p in self._vocabulario:
                if q in p and p not in hay:
                    hay[p] = 1
        if len(q) >= 3 and len(hay) < MAXIMO:
            tope = 1 if len(q) < 8 else 2
            comunes: dict = {}
            for b in _bigramas(q):
                for p in self._con.get(b, ()):
                    comunes[p] = comunes.get(p, 0) + 1
            minimo = max(1, len(q) - 1 - 2 * tope)
            probar = sorted((p for p, n in comunes.items() if n >= minimo and p not in hay and len(p) >= len(q) - tope),
                            key=lambda p: (-comunes[p], abs(len(p) - len(q))))
            for p in probar[:150]:
                d = _distancia_prefijo(q, p, tope)
                if d <= tope:
                    hay[p] = 1 + d
        self._cache[q] = hay
        return hay

    def buscar(self, consulta: str) -> list:
        """Las mejores `MAXIMO` entradas: cada palabra escrita tiene que encajar con alguna suya."""
        partes = normalizar(consulta).split()
        if not partes:
            return self.entradas[:MAXIMO]
        total = None
        for q in partes:
            esta: dict = {}
            for p, castigo in self._palabras(q).items():
                for n in self._de[p]:
                    if castigo < esta.get(n, 99):
                        esta[n] = castigo
            total = esta if total is None else {n: total[n] + c for n, c in esta.items() if n in total}
            if not total:
                return []
        puesto = self._puesto
        mejores = heapq.nsmallest(MAXIMO, total, key=lambda n: (total[n], puesto[n]))
        return [self.entradas[n] for n in mejores]


# ════════════════════════════════════════════════════════════ la ventana

def disponible(estado: dict) -> bool:
    return bool(estado.get('mi_equipo') and estado.get('liga')
                and estado.get('current_screen', 'menu') not in NO_SALE
                and estado.get('team_contexto') != 'amistoso'
                and not any(estado.get(k) for k in ('comparar', 'estatus', 'texto_activo', 'ayuda_abierta', 'aviso_musica',
                                                    'anim_horas', 'osk', 'team_form_abierto', 'team_afines_abierto'))
                and not navegacion.hay_ventana())


def abrir(estado: dict) -> None:
    indice = Indice(estado)
    estado['salto'] = {'indice': indice, 'texto': '', 'sel': 0, 'res': indice.buscar('')}
    estado['texto_activo'] = True


def cerrar(estado: dict) -> None:
    if estado.pop('salto', None) is not None:
        estado.pop('texto_activo', None)
        estado.pop('osk', None)


def rect_resultado(i: int) -> pygame.Rect:
    return pygame.Rect(R_CAJA.x, R_CAJA.bottom + 10 + i * 45, R_CAJA.width, 42)


def _dejar_direccion(estado: dict) -> None:
    """Salir de Dirección de un salto: un once válido se queda; uno roto vuelve como estaba."""
    from alpha_football import formaciones as F
    from alpha_football.ui import team_screen as T
    mi, alin = estado.get('mi_equipo'), estado.get('alineacion_activa')
    if alin is not None and '_original_alignment' in estado:
        F.normalizar_convocados(alin, mi.jugadores)
        if alin.es_valida(mi.jugadores):
            mi.alineacion_activa = alin
        else:
            alin.titulares = list(estado['_original_alignment'])
            alin.convocados = list(estado['_original_convocados'])
            alin.formacion = estado['_original_formacion']
    estado.pop('team_equipo_objetivo', None)
    T._salir_direccion(estado, False, False)


def ir(estado: dict, r: Entrada) -> None:
    """Cierra la caja y deja el estado listo para la pantalla del resultado."""
    cerrar(estado)
    actual = estado.get('current_screen')
    if actual == 'team_screen':
        _dejar_direccion(estado)
    for clave in ('plantilla_ficha', 'ficha_mercado', 'filtros_abierto', 'team_equipo_objetivo', 'match_mode'):
        estado.pop(clave, None)
    mi = estado.get('mi_equipo')
    destino, extra = None, {}
    if r.tipo == 'pantalla':
        destino, extra = r.dato
        extra = dict(extra)
        if destino == 'league_screen':
            M.ir_a_seccion(estado, extra['hub_tab'], actual)
        elif destino == 'options_screen':
            extra['options_return'] = actual if actual != destino else estado.get('options_return', 'league_screen')
        elif destino == 'save_slots_screen':
            extra['save_slots_return'] = 'league_screen'
    elif r.tipo == 'club':
        if r.dato is mi:
            destino, extra = 'plantilla_screen', {'plantilla_tab': 'jugadores'}
        else:
            destino, extra = 'team_screen', {'team_equipo_objetivo': r.dato, 'team_contexto': 'carrera'}
    elif any(j is r.dato for j in mi.jugadores):
        destino = 'plantilla_screen'
        extra = {'plantilla_tab': 'jugadores', 'plantilla_filtro': '', 'plantilla_ficha': True, 'plantilla_centrar': True,
                 'plantilla_sel': next(i for i, j in enumerate(mi.jugadores) if j is r.dato)}
    else:
        destino = 'buscador_screen'
        _preparar_buscador(estado, r.dato)
    estado.update(extra)
    estado['current_screen'] = destino
    if destino != actual:
        estado['pantalla_anterior'] = actual
        estado['ayuda_pagina'] = 0


def _preparar_buscador(estado: dict, j) -> None:
    """El buscador con ese nombre ya buscado y su ficha abierta."""
    from alpha_football.ui import buscador_screen as B
    estado.pop('busq', None)
    b = B._estado_busq(estado)
    b['filtros']['nombre'], b['buscado'] = j.nombre_completo, True
    B._actualizar(estado)
    b['sel'] = next((i for i, (x, _c, _e) in enumerate(estado['busq_resultados']) if x is j), 0)
    b['scroll'] = max(0, b['sel'] - B.FILAS_VISIBLES + 1)
    estado['ficha_mercado'] = True


def manejar_evento(estado: dict, ev) -> bool:
    """True si el evento es del salto (abrirlo, o cualquiera de teclas y clics mientras está abierto)."""
    v = estado.get('salto')
    if v is None:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_k and disponible(estado):       # K sola o con Ctrl
            abrir(estado)
            return True
        return False
    if ev.type == pygame.MOUSEWHEEL:
        return True
    if ev.type == pygame.MOUSEBUTTONDOWN:
        if ev.button == 1:
            i = next((i for i in range(len(v['res'])) if rect_resultado(i).collidepoint(ev.pos)), None)
            if i is not None:
                ir(estado, v['res'][i])
            elif not R_VENTANA.collidepoint(ev.pos):
                cerrar(estado)
        return True
    if ev.type != pygame.KEYDOWN:
        return False
    if ev.key == pygame.K_ESCAPE:
        cerrar(estado)
    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        if v['res']:
            ir(estado, v['res'][v['sel']])
    elif ev.key in (pygame.K_UP, pygame.K_DOWN):
        v['sel'] = (v['sel'] + (1 if ev.key == pygame.K_DOWN else -1)) % max(1, len(v['res']))
    elif ev.key == pygame.K_k and ev.mod & pygame.KMOD_CTRL:
        if getattr(ev, 'mando', None):          # con el control, otra vez el mismo botón saca el teclado
            from alpha_football.ui import teclado_virtual
            teclado_virtual.abrir(estado, 'texto')
        else:
            cerrar(estado)
    else:
        texto = v['texto']
        if ev.key == pygame.K_BACKSPACE:
            texto = texto[:-1]
        elif ev.unicode and ev.unicode.isprintable():
            texto = (texto + ev.unicode)[:40]
        if texto != v['texto']:
            v.update(texto=texto, sel=0, res=v['indice'].buscar(texto))
    return True


def dibujar(screen, estado: dict) -> None:
    v = estado.get('salto')
    if v is None:
        return
    try:
        mouse = pygame.mouse.get_pos()
        M.ventana(screen, R_VENTANA, "Salto rápido")
        navegacion.propio()
        M.texto(screen, "Enter abre  ·  Esc cierra", (R_VENTANA.right - 18, R_VENTANA.y + 24), 16, color=M.GRIS_CLARO,
                ancla='midright')
        M.campo(screen, R_CAJA, v['texto'], True, registrar=False)
        if not v['texto']:
            M.texto(screen, "Escribe una pantalla, un jugador o un club", (R_CAJA.x + 18, R_CAJA.centery), 17, color=M.GRIS,
                    ancla='midleft')
        for i, r in enumerate(v['res']):
            caja = rect_resultado(i)
            color, segundo = M.fila(screen, caja, i == v['sel'], caja.collidepoint(mouse))
            M.texto(screen, r.texto, (caja.x + 12, caja.centery), 20, 'negrita', color, 'midleft', 270, 15)
            M.texto(screen, r.detalle, (caja.x + 296, caja.centery), 16, color=segundo, ancla='midleft', ancho=278)
            M.texto(screen, TIPOS[r.tipo][1], (caja.right - 12, caja.centery), 14, 'negrita', segundo, 'midright')
        if not v['res']:
            M.texto(screen, "Ni rastro. ¿Seguro que no se retiró?", (R_CAJA.centerx, R_CAJA.bottom + 60), 20, 'negrita',
                    ancla='center')
    except Exception as e:
        logger.error(f"No se pudo dibujar el salto rápido: {e}", exc_info=True)
        cerrar(estado)
