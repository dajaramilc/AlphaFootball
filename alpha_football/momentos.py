# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LOS GRANDES MOMENTOS
Lo que merece una escena a pantalla completa: un título, el fichaje de una figura, el debut de un canterano, una cifra
redonda, la despedida de una leyenda, un descenso y tu llegada a otro club. Aquí solo se anotan; los pinta
ui/momento_screen.py cuando se vuelve al menú de la carrera y se pueden volver a ver desde «Momentos».

datos_carrera['momentos'] = {'lista': [momento...], 'cola': [id...], 'n': último id}
momento: {'id', 'tipo', 'temporada', 'jornada', 'club', 'clave', 'jugador': ficha corta o None, ...lo propio del tipo}
"""
from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Any, Optional

logger = logging.getLogger(__name__)

TIPOS = {'inicio': "Primer día", 'fundacion': "Fundación", 'titulo': "Título", 'ascenso': "Ascenso", 'descenso': "Descenso", 'fichaje': "Fichaje", 'debut': "Debut",
         'goles': "Goleador", 'partidos': "Símbolo", 'leyenda': "Despedida", 'llegada': "Nuevo club"}
MAX_LISTA, MAX_COLA = 80, 4
HITOS_GOLES = (25, 50, 100, 150, 200, 300)
HITOS_PARTIDOS = (100, 200, 300, 400)
FIGURAS = 3                     # un fichaje se presenta en el estadio si queda entre los tres mejores
PARTIDOS_LEYENDA = 60
EDAD_DEBUT = 21


def _libro(estado: dict) -> dict:
    dc = estado.setdefault('datos_carrera', {})
    m = dc.get('momentos')
    if not isinstance(m, dict) or not isinstance(m.get('lista'), list):
        m = dc['momentos'] = {'lista': [], 'cola': [], 'n': 0}
    return m


def _ficha(j: Any) -> Optional[dict]:
    """Lo justo para volver a dibujarlo aunque ya no esté en el juego."""
    if j is None:
        return None
    return {'id': int(getattr(j, 'id', 0) or 0), 'nombre': str(getattr(j, 'nombre', '') or ''),
            'apellido': str(getattr(j, 'apellido', '') or ''), 'edad': int(getattr(j, 'edad', 25) or 25),
            'posicion': str(getattr(j, 'posicion', 'MED') or 'MED'), 'overall': int(getattr(j, 'overall', 70) or 70),
            'nacionalidad': str(getattr(j, 'nacionalidad', '') or ''), 'dorsal': int(getattr(j, 'dorsal', 0) or 0)}


def jugador_de(estado: dict, m: dict) -> Any:
    """El jugador del momento: el de verdad si sigue en el juego; si no, uno armado con su ficha."""
    f = m.get('jugador')
    if not f:
        return None
    nombre = f"{f['nombre']} {f['apellido']}".strip()
    for j in getattr(estado.get('mi_equipo'), 'jugadores', None) or []:
        if j.id == f['id'] and j.apellido == f['apellido']:
            return j
    return SimpleNamespace(**f, nombre_completo=nombre)


def anotar(estado: dict, tipo: str, clave: str, jugador: Any = None, club: str = '', en_cola: bool = True, **datos) -> bool:
    """Lo guarda y lo deja en cola (con `en_cola=False` queda solo en el libro). `clave` evita contar dos veces lo mismo. Nunca lanza."""
    try:
        if not estado or estado.get('mi_equipo') is None:
            return False
        libro = _libro(estado)
        clave = f"{tipo}:{clave}"
        if any(m.get('clave') == clave for m in libro['lista']):
            return False
        libro['n'] = int(libro.get('n', 0) or 0) + 1
        libro['lista'].append({'id': libro['n'], 'tipo': tipo, 'clave': clave, 'temporada': int(estado.get('temporada', 1) or 1),
                               'jornada': int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1),
                               'club': club or estado['mi_equipo'].nombre, 'jugador': _ficha(jugador), **datos})
        libro['lista'] = libro['lista'][-MAX_LISTA:]
        if en_cola:
            libro['cola'] = (list(libro.get('cola') or []) + [libro['n']])[-MAX_COLA:]
        return True
    except Exception as e:
        logger.error(f"momentos: no se pudo anotar {tipo}: {e}", exc_info=True)
        return False


def lista(estado: dict) -> list:
    """Los guardados, el más nuevo primero."""
    m = (estado.get('datos_carrera') or {}).get('momentos')
    return list(reversed(m['lista'])) if isinstance(m, dict) and isinstance(m.get('lista'), list) else []


def pendiente(estado: dict) -> Optional[dict]:
    m = (estado.get('datos_carrera') or {}).get('momentos')
    if not isinstance(m, dict) or not m.get('cola'):
        return None
    por_id = {x.get('id'): x for x in m.get('lista') or []}
    while m['cola'] and m['cola'][0] not in por_id:
        m['cola'].pop(0)
    return por_id[m['cola'][0]] if m['cola'] else None


def visto(estado: dict, m: dict) -> None:
    libro = _libro(estado)
    libro['cola'] = [i for i in libro.get('cola') or [] if i != m.get('id')]


# ════════════════════════════════════════════════════════════ el primer día
def _once(eq: Any) -> float:
    m = sorted((j.overall for j in getattr(eq, 'jugadores', None) or []), reverse=True)[:11]
    return sum(m) / len(m) if m else 0


def talla(estado: dict) -> str:
    """Qué clase de club te tocó, por su plantel frente a los de su liga: 'gigante', 'grande', 'modesto' (primera),
    'dormido' o 'humilde' (segunda)."""
    mi, liga = estado['mi_equipo'], estado.get('liga')
    orden = sorted(getattr(liga, 'equipos', None) or [mi], key=_once, reverse=True)
    puesto, n = next((i for i, e in enumerate(orden) if e is mi), 0), len(orden)
    if int(getattr(liga, 'division', 1) or 1) > 1:
        return 'dormido' if puesto < n / 2 else 'humilde'
    return 'gigante' if puesto < 2 or _once(mi) >= 84 else 'grande' if puesto < n * .4 else 'modesto'


PRIMER_DIA = {   # talla -> (titular, cuerpo, qué dice la figura, su titular)
    'gigante': ("{dt} toma el mando de {club}", "Hubo más cámaras que preguntas. En {club} se gana o se explica, y las explicaciones aquí duran poco.",
                "El míster ya sabe dónde llegó. La vitrina está ahí para que la mire todos los días.", "{j} le muestra la vitrina al técnico"),
    'grande': ("{club} le entrega el equipo a {dt}", "La hinchada llenó la tribuna del entrenamiento. Quiere pelear arriba, y que nadie le pida paciencia.",
               "Hay plantel para dar pelea. Ahora falta que la pelota se entere.", "{j}: «Hay plantel para dar pelea»"),
    'modesto': ("{dt} llega a {club} con más ganas que plata", "La presentación fue en la sala de siempre, con tinto y galletas. La meta es sumar temprano y dormir tranquilos.",
                "Aquí nadie promete copas. Prometemos correr.", "{j}: «Prometemos correr»"),
    'dormido': ("{dt} quiere despertar a {club}", "Segunda división y vitrina con polvo. En {club} todos hablan del ascenso, aunque algunos solo en voz baja.",
                "Este equipo no es para esta división. Que se note en la tabla.", "{j}: «Este equipo no es de segunda»"),
    'humilde': ("{club} presenta a {dt} en la cancha auxiliar", "La nómina cabe en una servilleta y el perro del estadio salió en todas las fotos. Desde ahí, todo es ganancia.",
                "Somos pocos y nos conocemos. Eso ya es media táctica.", "{j}: «Somos pocos y nos conocemos»"),
}


def _noticias_del_primer_dia(estado: dict, clase: str, figura: Any) -> None:
    """Para que la carrera no arranque con el periódico en blanco."""
    from alpha_football import noticias as N
    mi, liga = estado['mi_equipo'], estado.get('liga')
    dt = estado.get('dt_nombre') or "El nuevo técnico"
    titular, cuerpo, dice, corto = PRIMER_DIA[clase]
    rivales = [e for e in getattr(liga, 'equipos', None) or [] if e is not mi]
    if rivales:
        top = sorted(rivales, key=_once, reverse=True)[:2]
        N.publicar(estado, 'otro', N.titular(f"Arranca {liga.nombre}: {top[0].nombre}, el rival a vencer", f"{top[0].nombre}, el rival a vencer"),
                   f"{N.negrita(top[0].nombre)} sale de favorito" + (f", con {top[1].nombre} respirándole en la nuca" if len(top) > 1 else "")
                   + f". {mi.nombre} empieza con cero puntos, igual que todos. Por ahora.", importancia=3, categoria='previa', equipos=top)
    if figura is not None:
        N.publicar(estado, 'declaracion', N.titular(corto.format(j=figura.nombre_completo), corto.format(j=figura.apellido), f"Habló {figura.apellido}"),
                   f"{N.negrita(figura.nombre_completo)}, la figura del plantel, recibió a {dt} con una frase: «{dice}»", importancia=4, equipos=[mi], jugadores=[figura])
    N.publicar(estado, 'dt_cambio', N.titular(titular.format(dt=dt, club=mi.nombre), titular.format(dt=dt, club=getattr(mi, 'nombre_corto', '') or mi.nombre),
                                              f"{mi.nombre} tiene técnico nuevo"),
               cuerpo.format(dt=dt, club=mi.nombre), importancia=5, equipos=[mi])


def inicio(estado: dict) -> None:
    """Empieza la carrera: tu llegada, distinta según el club, o la fundación si el club lo creaste tú."""
    try:
        mi, propio = estado['mi_equipo'], (estado.get('datos_carrera') or {}).get('club_propio')
        datos = {'talla': talla(estado), 'media': round(_once(mi)), 'caja': int(getattr(mi, 'balance', 0) or 0),
                 'liga': getattr(estado.get('liga'), 'nombre', ''), 'division': int(getattr(estado.get('liga'), 'division', 1) or 1)}
        figura = max(mi.jugadores, key=lambda j: (j.posicion != 'POR', j.overall), default=None)
        if isinstance(propio, dict):
            anotar(estado, 'fundacion', mi.nombre, figura, historia=str(propio.get('historia') or 'personalizada'),
                   plaza=str(propio.get('reemplaza') or propio.get('reemplazado') or ''), ciudad=str(propio.get('ciudad') or ''), **datos)
        else:
            anotar(estado, 'inicio', mi.nombre, figura, **datos)
            _noticias_del_primer_dia(estado, datos['talla'], figura)
    except Exception as e:
        logger.error(f"momentos: inicio: {e}", exc_info=True)


# ════════════════════════════════════════════════════════════ qué merece un momento
def titulo(estado: dict, codigo: str, temporada: Optional[int] = None) -> bool:
    """Ganaste algo: 'liga', 'liga2', 'ascenso', 'copa_nacional', 'intercontinental' o una copa internacional."""
    try:
        from alpha_football.album import NOMBRE_TITULO
        t = int(temporada or estado.get('temporada', 1) or 1)
        mi, liga = estado['mi_equipo'], estado.get('liga')
        if codigo == 'ascenso':
            return anotar(estado, 'ascenso', f"{t}", temporada_de=t)
        nombre = getattr(liga, 'nombre', '') if codigo in ('liga', 'liga2') else NOMBRE_TITULO.get(codigo, "Copa")
        datos = {}
        if codigo in ('liga', 'liga2'):
            datos = {'puntos': int(mi.puntos), 'gf': int(mi.gf), 'gc': int(mi.gc), 'pj': int(mi.pj)}
        return anotar(estado, 'titulo', f"{t}:{codigo}", max(mi.jugadores, key=lambda j: (j.posicion != 'POR', j.overall), default=None),
                      codigo=codigo, nombre=nombre, temporada_de=t, **datos)
    except Exception as e:
        logger.error(f"momentos: título {codigo}: {e}", exc_info=True)


def fichaje(estado: dict, j: Any) -> None:
    """Llegó alguien: si queda entre los mejores del club, se presenta en el estadio."""
    try:
        mi = estado.get('mi_equipo')
        if mi is None or getattr(j, 'overall', 0) < sorted((x.overall for x in mi.jugadores), reverse=True)[:FIGURAS][-1]:
            return
        pase = next((p for p in reversed((estado.get('datos_carrera') or {}).get('historial_pases') or [])
                     if p.get('jugador') == j.nombre_completo), {})
        anotar(estado, 'fichaje', f"{mi.nombre}:{j.nombre_completo}:{estado.get('temporada', 1)}", j,
               de=str(pase.get('de') or ''), monto=int(pase.get('monto', 0) or 0))
    except Exception as e:
        logger.error(f"momentos: fichaje: {e}", exc_info=True)


def partido(estado: dict, j: Any, ficha: dict, antes: dict, ahora: dict, goles: int, nota: float) -> None:
    """Lo llama el álbum tras cada partido con los totales del jugador en el club (`pj` y `g`), antes y después."""
    try:
        club = estado['mi_equipo'].nombre
        if antes['pj'] == 0 and ficha.get('como') == 'cantera' and int(getattr(j, 'edad', 99) or 99) <= EDAD_DEBUT:
            anotar(estado, 'debut', f"{club}:{ficha.get('n')}", j, goles=int(goles), nota=round(float(nota or 0), 1))
        for campo, tipo, hitos in (('g', 'goles', HITOS_GOLES), ('pj', 'partidos', HITOS_PARTIDOS)):
            for h in hitos:
                if antes[campo] < h <= ahora[campo]:
                    anotar(estado, tipo, f"{club}:{ficha.get('n')}:{h}", j, cifra=h, pj=ahora['pj'], g=ahora['g'])
    except Exception as e:
        logger.error(f"momentos: partido: {e}", exc_info=True)


def leyenda(estado: dict, j: Any) -> None:
    """Se retira uno tuyo que dejó huella."""
    try:
        from alpha_football import album
        # se lee sin sincronizar: su relevo ya ocupa el puesto y el álbum lo daría por ido sin saber que se retiró
        fichas = ((estado.get('datos_carrera') or {}).get('album') or {}).get('jugadores') or {}
        r = next((album.resumen(f) for f in fichas.values() if f.get('n') == j.nombre_completo), None)
        if r and (r['pj'] >= PARTIDOS_LEYENDA or r['titulos'] >= 2 and r['pj'] >= PARTIDOS_LEYENDA // 2):
            otra = any(m['tipo'] == 'leyenda' and m['temporada'] == estado.get('temporada', 1) for m in lista(estado))
            anotar(estado, 'leyenda', j.nombre_completo, j, en_cola=not otra, pj=int(r['pj']), g=int(r['g']), titulos=int(r['titulos']))
    except Exception as e:
        logger.error(f"momentos: leyenda: {e}", exc_info=True)


def descenso(estado: dict, temporada: int) -> None:
    anotar(estado, 'descenso', f"{temporada}", temporada_de=int(temporada))


def llegada(estado: dict, de: str, a: str) -> None:
    anotar(estado, 'llegada', f"{a}:{estado.get('temporada', 1)}", club=a, de=de)


def campeon_de_liga(estado: dict) -> bool:
    """Al abrir el resumen de la temporada: si saliste campeón y aún no se festejó, lo deja en cola."""
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    if mi is None or not getattr(liga, 'equipos', None) or max(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf)) is not mi:
        return False
    codigo = 'liga' if int(getattr(liga, 'division', 1) or 1) == 1 else 'liga2'
    return bool(titulo(estado, codigo))


def campeon_de_copa(estado: dict) -> str:
    """Quién ganó la copa internacional que juegas ('' si aún no hay campeón)."""
    from alpha_football import competiciones as CP
    t = CP.tipo_copa_user(estado)
    return str((CP.copa(estado, t) or {}).get('campeon') or '') if t else ''


def revisar_copa(estado: dict) -> None:
    """¿Acabas de ganar la copa internacional? La final no avisa a nadie: se mira al volver al menú."""
    try:
        from alpha_football import competiciones as CP
        t = CP.tipo_copa_user(estado)
        if t and (CP.copa(estado, t) or {}).get('campeon') == estado['mi_equipo'].nombre:
            titulo(estado, t)
    except Exception as e:
        logger.error(f"momentos: copa: {e}")
