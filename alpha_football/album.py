# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Álbum del club: la historia de todos los jugadores que has tenido.

Vive en datos_carrera['album'] y se guarda con la partida. Todo es texto y números (nada de objetos):
    {'v': 1, 'club': 'Mi Club', 'jugadores': {'id|Nombre': ficha}}
Cada ficha: n, pos, nac, como ('estaba'|'fichaje'|'libre'|'cantera'|'prestamo'|'relevo'), precio, origen,
llega, m0 / mmax / mult (media al llegar, máxima y última), sale (None o [temporada, destino, monto, motivo]),
tit y prem (listas "temporada:código") y filas {"temporada|Club": "pj,g,a,v,suma_nota,notas,cpj,cg,ca,cv,media"}.
En cada fila los primeros cuatro son el total (liga + copas) y los c* la parte de copa.

Los números se anotan partido a partido (desarrollo.desarrollar_plantilla_post_partido → anotar_partido): así
no se pierde nada al cerrar la temporada, ni se cuenta lo que hizo antes de llegar o después de irse.
Sin UI.
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Optional

from alpha_football import momentos

logger = logging.getLogger(__name__)

VERSION = 1
CAMPOS = ('pj', 'g', 'a', 'v', 'sn', 'n', 'cpj', 'cg', 'ca', 'cv', 'media')
ID_GENERADOS = 700000          # regens y canteranos (datos_carrera['regen_id'])
NOMBRE_TITULO = {'liga': "Liga", 'liga2': "Liga de 2ª", 'ascenso': "Ascenso", 'champions': "Champions",
                 'libertadores': "Libertadores", 'intercontinental': "Intercontinental",
                 'copa_nacional': "Copa nacional"}
NOMBRE_PREMIO = {'balon_oro': "Balón de Oro", 'sudamericano': "Sudamericano del Año", 'goleador': "Goleador de la liga"}

_vinculo: dict = {'estado': None, 'copa': 0}


# ════════════════════════════════════════════════════════════ enganche con el juego
def vincular(estado: dict) -> None:
    """La partida en curso (main.py en cada cuadro). Si cambió la plantilla, pone el álbum al día."""
    _vinculo['estado'] = estado
    mi = estado.get('mi_equipo')
    if mi is None:
        return
    firma = (getattr(mi, 'nombre', ''), estado.get('temporada'), tuple(map(id, getattr(mi, 'jugadores', []) or [])))
    if estado.get('_album_firma') != firma:
        estado['_album_firma'] = firma
        sincronizar(estado)


@contextmanager
def en_copa():
    """Lo que se juegue dentro del bloque cuenta como copa."""
    _vinculo['copa'] += 1
    try:
        yield
    finally:
        _vinculo['copa'] -= 1


def anotar_partido(equipo, reporte: list, goles_contra: int) -> None:
    """Suma un partido a los tuyos. Si `equipo` no es tu club, no hace nada. Nunca lanza."""
    estado = _vinculo['estado']
    try:
        if estado is None or equipo is None or equipo is not estado.get('mi_equipo') or not reporte:
            return
        copa = _vinculo['copa'] > 0
        clave_fila = f"{_temporada(estado)}|{equipo.nombre}"
        album = sincronizar(estado)
        claves = {id(j): k for k, j in _emparejar(album, equipo.jugadores).items()}
        for r in reporte:
            j = r.get('obj')
            ficha = album['jugadores'].get(claves.get(id(j)))
            if ficha is None:
                continue
            f, antes = leer_fila(ficha['filas'].get(clave_fila)), resumen(ficha)
            gol, asi = int(r.get('goles', 0) or 0), int(r.get('asistencias', 0) or 0)
            valla = int(j.posicion == 'POR' and goles_contra == 0)
            for campo, val in (('pj', 1), ('g', gol), ('a', asi), ('v', valla)):
                f[campo] += val
                if copa:
                    f['c' + campo] += val
            f['sn'] = round(f['sn'] + float(r.get('nota', 0) or 0), 1)
            f['n'] += 1
            f['media'] = _media(ficha, j)
            ficha['filas'][clave_fila] = _escribir_fila(f)
            momentos.partido(estado, j, ficha, antes, {'pj': antes['pj'] + 1, 'g': antes['g'] + gol}, gol, r.get('nota', 0))
    except Exception as e:
        logger.error(f"album: no se pudo anotar el partido: {e}", exc_info=True)


def cerrar_temporada(estado: dict, temporada: int, campeones_copas: Optional[dict] = None) -> None:
    """Con la tabla final todavía puesta y antes de poner nada a cero: media al cierre, títulos y goleador."""
    try:
        mi, liga = estado.get('mi_equipo'), estado.get('liga')
        if mi is None or liga is None:
            return
        album = sincronizar(estado, sale_en=temporada, temporada=temporada)
        pares = _emparejar(album, mi.jugadores)
        clave_fila = f"{temporada}|{mi.nombre}"
        for k, j in pares.items():
            ficha = album['jugadores'][k]
            f = leer_fila(ficha['filas'].get(clave_fila))
            f['media'] = _media(ficha, j)
            ficha['filas'][clave_fila] = _escribir_fila(f)
        codigos = []
        if liga.equipos and max(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf)) is mi:
            codigos.append('liga' if int(getattr(liga, 'division', 1) or 1) == 1 else 'liga2')
        codigos += [t for t, club in (campeones_copas or {}).items() if club == mi.nombre and t in NOMBRE_TITULO]
        for cod in codigos:
            for k in pares:
                _sumar(album['jugadores'][k]['tit'], f"{temporada}:{cod}")
        tope = max((j.goles_liga for e in liga.equipos for j in e.jugadores), default=0)
        for k, j in pares.items():
            if tope > 0 and j.goles_liga == tope:
                _sumar(album['jugadores'][k]['prem'], f"{temporada}:goleador")
    except Exception as e:
        logger.error(f"album: no se pudo cerrar la temporada {temporada}: {e}", exc_info=True)


def anotar_titulo(estado: dict, codigo: str, temporada: Optional[int] = None) -> None:
    """Un título ganado ahora mismo (ascenso, Intercontinental): para todos los que están en la plantilla."""
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return
        t = int(temporada or _temporada(estado))
        album = sincronizar(estado)
        for k in _emparejar(album, mi.jugadores):
            _sumar(album['jugadores'][k]['tit'], f"{t}:{codigo}")
        momentos.titulo(estado, codigo, t)
        if codigo == 'intercontinental':          # los demás títulos cuentan al cerrar la temporada
            from alpha_football import crecimiento
            crecimiento.mover(estado, 'vitrina', 5, "Copa Intercontinental")
    except Exception as e:
        logger.error(f"album: no se pudo anotar el título {codigo}: {e}", exc_info=True)


def anotar_premio(estado: dict, premio: str, datos: dict) -> None:
    """Balón de Oro o Sudamericano del Año, si el ganador estaba contigo la temporada del premio."""
    try:
        album = (estado.get('datos_carrera') or {}).get('album')
        g, t = (datos or {}).get('ganador') or {}, (datos or {}).get('temporada')
        if not isinstance(album, dict) or not g or premio not in NOMBRE_PREMIO:
            return
        for ficha in album.get('jugadores', {}).values():
            if ficha.get('n') == g.get('nombre') and f"{t}|{g.get('equipo')}" in ficha.get('filas', {}):
                _sumar(ficha['prem'], f"{t}:{premio}")
                return
    except Exception as e:
        logger.error(f"album: no se pudo anotar el premio {premio}: {e}", exc_info=True)


# ════════════════════════════════════════════════════════════ plantilla: llegadas y salidas
def sincronizar(estado: dict, sale_en: Optional[int] = None, temporada: Optional[int] = None) -> dict:
    """Iguala el álbum con tu plantilla: ficha al que llega y cierra al que ya no está. Se puede llamar
    cuantas veces haga falta. `sale_en`: temporada en la que se apunta a los que se fueron."""
    dc = estado.setdefault('datos_carrera', {})
    album = dc.get('album')
    mi = estado.get('mi_equipo')
    nuevo = not isinstance(album, dict) or not isinstance(album.get('jugadores'), dict)
    if nuevo:
        album = dc['album'] = {'v': VERSION, 'club': getattr(mi, 'nombre', ''), 'jugadores': {}}
    if mi is None:
        return album
    try:
        t = int(temporada or _temporada(estado))
        fichas = album['jugadores']
        cambio_de_club = album.get('club') not in (None, '', mi.nombre)
        pares = _emparejar(album, mi.jugadores)
        for k, ficha in list(fichas.items()):
            if ficha.get('sale') is None and k not in pares:
                de = album.get('club') or mi.nombre
                salida = _salida(estado, ficha, de, int(sale_en or t), cambio_de_club)
                if salida is None:
                    del fichas[k]                      # desapareció sin rastro y sin haber hecho nada
                else:
                    ficha['sale'] = salida
        llegadas = _llegadas(estado, mi.nombre)
        dueno = {id(j): k for k, j in pares.items()}
        for j in mi.jugadores:
            k = dueno.get(id(j))
            if k is None:
                k = _clave(j)
                n = 2
                while k in fichas:
                    k, n = f"{_clave(j)}#{n}", n + 1
                fichas[k] = _ficha_nueva(estado, j, mi, t, llegadas, nuevo)
            ficha = fichas[k]
            ficha['sale'] = None
            _media(ficha, j)
        album['club'] = mi.nombre
        if nuevo:
            _reconstruir(estado, album, mi)
    except Exception as e:
        logger.error(f"album: no se pudo poner al día: {e}", exc_info=True)
    return album


def _clave(j) -> str:
    return f"{getattr(j, 'id', 0)}|{j.nombre_completo}"


def _emparejar(album: dict, jugadores: list) -> dict:
    """{clave: jugador} de los que ya tienen ficha. Primero por id+nombre; si el id cambió (saves viejos,
    ids repetidos) o la ficha se reconstruyó sin id, por nombre."""
    fichas, pares, sueltos = album.get('jugadores', {}), {}, []
    for j in jugadores:
        base, n, k = _clave(j), 2, _clave(j)
        while k in pares and f"{base}#{n}" in fichas:
            k, n = f"{base}#{n}", n + 1
        if k in fichas and k not in pares:
            pares[k] = j
        else:
            sueltos.append(j)
    for j in sueltos:
        k = next((k for k, f in fichas.items() if k not in pares and f.get('n') == j.nombre_completo
                  and f.get('pos') == j.posicion), None)
        if k is not None:
            pares[k] = j
    return pares


def _llegadas(estado: dict, club: str) -> dict:
    """{nombre: último pase hacia `club`}."""
    return {h.get('jugador'): h for h in (estado.get('datos_carrera') or {}).get('historial_pases') or []
            if h.get('a') == club}


def _ficha(nombre: str, pos: str, nac: str, como: str, precio: int, origen: str, llega, media: int) -> dict:
    return {'n': nombre, 'pos': pos, 'nac': nac, 'como': como, 'precio': int(precio or 0), 'origen': origen,
            'llega': llega, 'm0': int(media or 0), 'mmax': int(media or 0), 'mult': int(media or 0),
            'sale': None, 'tit': [], 'prem': [], 'filas': {}}


def _ficha_nueva(estado: dict, j, mi, t: int, llegadas: dict, inicial: bool) -> dict:
    pase = llegadas.get(j.nombre_completo)
    prestamo = getattr(j, 'prestamo', None) or {}
    como, precio, origen, llega, media = 'estaba', 0, '', t, j.overall
    if prestamo and prestamo.get('dueno') != mi.nombre:
        como, origen = 'prestamo', str(prestamo.get('dueno') or '')
    elif getattr(j, 'canterano', '') == mi.nombre:
        como = 'cantera'
    elif pase:
        precio, origen = int(pase.get('monto', 0) or 0), str(pase.get('de', ''))
        como = 'libre' if origen.startswith('Libre') else 'fichaje'
    elif int(getattr(j, 'id', 0) or 0) >= ID_GENERADOS:
        como = 'relevo'
    if inicial:
        cambios = (estado.get('datos_carrera') or {}).get('clubes_dirigidos') or []
        desde = int(cambios[-1].get('temporada', 1) or 1) if cambios else 1
        llega = max(desde, int((pase or {}).get('temporada', 0) or 0) or int(getattr(j, 'llegada', 0) or 0) or desde)
    if pase and como in ('fichaje', 'libre'):
        media = int(pase.get('media', 0) or media)
    ficha = _ficha(j.nombre_completo, j.posicion, getattr(j, 'nacionalidad', '') or '', como, precio, origen,
                   llega, media)
    if inicial:
        _sembrar(estado, ficha, j, mi, pase)
    return ficha


def _sembrar(estado: dict, ficha: dict, j, mi, pase) -> None:
    """Partida vieja: los números de la temporada en curso, solo si se sabe que todos fueron contigo."""
    t = _temporada(estado)
    llegada_dt = (estado.get('datos_carrera') or {}).get('llegada_club') or {}
    if llegada_dt.get('club') == mi.nombre and int(llegada_dt.get('temporada', -1)) == t:
        return
    if pase and int(pase.get('temporada', 0) or 0) == t and int(pase.get('jornada', 1) or 1) > 1:
        return
    f = leer_fila(None)
    liga = int(getattr(j, 'partidos_jugados', 0) or 0)
    f.update(pj=liga, g=int(j.goles or 0), a=int(j.asistencias or 0), v=int(j.porterias_cero or 0), n=liga,
             sn=round(float(j.promedio_nota or 0) * liga, 1), media=j.overall)
    for copa in ((estado.get('datos_carrera') or {}).get('copas') or {}).values():
        s = ((copa or {}).get('stats') or {}).get(f"{mi.nombre}|{j.nombre_completo}")
        if s:
            for campo, viejo in (('pj', 'pj'), ('g', 'goles'), ('a', 'asist')):
                f[campo] += int(s.get(viejo, 0) or 0)
                f['c' + campo] += int(s.get(viejo, 0) or 0)
            f['cv'] += int(s.get('vallas', 0) or 0)
    if f['pj']:
        ficha['filas'][f"{t}|{mi.nombre}"] = _escribir_fila(f)


def _salida(estado: dict, ficha: dict, de: str, t: int, cambio_de_club: bool) -> Optional[list]:
    """[temporada, destino, monto, motivo] de quien ya no está; None si no vale la pena recordarlo."""
    nombre = ficha.get('n')
    for h in reversed((estado.get('datos_carrera') or {}).get('historial_pases') or []):
        if h.get('jugador') == nombre and h.get('de') == de and int(h.get('temporada', 0) or 0) >= int(ficha.get('llega') or 0):
            destino, monto = str(h.get('a', '')), int(h.get('monto', 0) or 0)
            temp = min(t, int(h.get('temporada', t) or t))
            if destino.startswith('Libre'):
                return [temp, "Agente libre", 0, 'libre']
            return [temp, destino, monto, 'venta']
    if any(r.get('nombre') == nombre and r.get('equipo') == de for r in estado.get('retiros_ultimos') or []):
        return [t, "Retiro", 0, 'retiro']
    club, j = _buscar(estado, nombre)
    if cambio_de_club:
        return [t, de, 0, 'dt']
    if j is not None and (getattr(j, 'prestamo', None) or {}).get('dueno') == de:
        return [t, club, 0, 'cedido']
    if ficha.get('como') == 'prestamo':
        return [t, ficha.get('origen') or club, 0, 'fin_prestamo']
    if j is not None:
        return [t, club, 0, 'otro']
    if ficha.get('filas') or ficha.get('tit'):
        return [t, "?", 0, 'otro']
    return None


def _clubes(estado: dict):
    """Todos los clubes de la partida (sin repetir)."""
    ligas = [estado.get('liga')]
    for clave in ('primera_division', 'segunda_division'):
        ligas += list((estado.get(clave) or {}).values())
    vistos = set()
    for liga in ligas:
        for eq in getattr(liga, 'equipos', None) or []:
            if id(eq) not in vistos:
                vistos.add(id(eq))
                yield eq


def _buscar(estado: dict, nombre: str) -> tuple:
    for eq in _clubes(estado):
        for j in eq.jugadores:
            if j.nombre_completo == nombre:
                return eq.nombre, j
    for j in estado.get('free_agents_list') or []:
        if getattr(j, 'nombre_completo', '') == nombre:
            return "Agente libre", j
    return '', None


def indice_mundo(estado: dict) -> dict:
    """{nombre: (jugador, club)} de todos los que siguen en el juego (para «dónde está hoy»)."""
    indice = {j.nombre_completo: (j, "Agente libre") for j in estado.get('free_agents_list') or []
              if hasattr(j, 'nombre_completo')}
    for eq in _clubes(estado):
        for j in eq.jugadores:
            indice[j.nombre_completo] = (j, eq.nombre)
    return indice


def _reconstruir(estado: dict, album: dict, mi) -> None:
    """Partida vieja: de historial_pases y del historial de campañas, lo que conste. Sin inventar."""
    dc = estado.get('datos_carrera') or {}
    actual = _temporada(estado)
    clubes: dict = {}                                       # {temporada: {clubes que dirigiste}}
    for h in estado.get('historial') or []:
        clubes.setdefault(int(h.get('temporada', 0) or 0), set()).add(h.get('equipo'))
    clubes.setdefault(actual, set()).add(mi.nombre)
    fichas = album['jugadores']
    llegadas: dict = {}
    for h in dc.get('historial_pases') or []:
        if not h.get('propio'):
            continue
        t, nombre = int(h.get('temporada', 1) or 1), h.get('jugador')
        mios = clubes.get(t, set())
        if h.get('a') in mios:
            llegadas[nombre] = h
        if h.get('de') not in mios or any(f['n'] == nombre and f['sale'] is None for f in fichas.values()):
            continue
        k = f"0|{nombre}"
        antes = llegadas.get(nombre)
        media = int((antes or h).get('media', 0) or 0)
        if k not in fichas:
            como = 'estaba'
            if antes:
                como = 'libre' if str(antes.get('de', '')).startswith('Libre') else 'fichaje'
            fichas[k] = _ficha(nombre, h.get('posicion', ''), '', como, (antes or {}).get('monto', 0),
                               str((antes or {}).get('de', '')), (antes or {}).get('temporada'), media)
        f = fichas[k]
        f['mult'] = int(h.get('media', 0) or f['mult'])
        f['mmax'] = max(f['mmax'], f['mult'])
        a = str(h.get('a', ''))
        f['sale'] = ([t, "Agente libre", 0, 'libre'] if a.startswith('Libre')
                     else [t, a, int(h.get('monto', 0) or 0), 'venta'])

    copas = {int(c.get('temporada', 0) or 0): c for c in dc.get('campeones_copas') or []}
    for h in estado.get('historial') or []:
        t, club = int(h.get('temporada', 0) or 0), h.get('equipo')
        if h.get('se_fue'):
            continue
        codigos = ['liga'] if h.get('pos') == 1 else []
        codigos += [c for c, campeon in (copas.get(t) or {}).items() if campeon == club and c in NOMBRE_TITULO]
        if not codigos:
            continue
        for k, f in fichas.items():
            llega, sale = f.get('llega'), f.get('sale')
            if llega is None or f.get('como') == 'relevo':
                continue
            presente = (t >= llega if f.get('como') == 'estaba' else t > llega)
            if sale is None:
                presente = presente and club == mi.nombre
            else:
                presente = presente and t < sale[0]
            if presente:
                for cod in codigos:
                    _sumar(f['tit'], f"{t}:{cod}")
    try:
        from alpha_football.premios import PREMIOS
        for premio in ('balon_oro', 'sudamericano'):
            for datos in dc.get(PREMIOS[premio]['palmares']) or []:
                g = datos.get('ganador') or {}
                t = datos.get('temporada')
                if g.get('equipo') not in clubes.get(t, set()):
                    continue
                for f in fichas.values():
                    if f['n'] == g.get('nombre') and f.get('llega') is not None and f['llega'] <= t \
                            and (f['sale'] is None or f['sale'][0] >= t):
                        _sumar(f['prem'], f"{t}:{premio}")
    except Exception as e:
        logger.error(f"album: no se pudieron recuperar los premios: {e}")


# ════════════════════════════════════════════════════════════ consultas
def _temporada(estado: dict) -> int:
    return int(estado.get('temporada', 1) or 1)


def _media(ficha: dict, j) -> int:
    ficha['mult'] = int(j.overall)
    ficha['mmax'] = max(int(ficha.get('mmax', 0) or 0), ficha['mult'])
    return ficha['mult']


def _sumar(lista: list, valor: str) -> None:
    if valor not in lista:
        lista.append(valor)


def leer_fila(texto: Optional[str]) -> dict:
    partes = str(texto or '').split(',')
    f = {}
    for i, campo in enumerate(CAMPOS):
        try:
            f[campo] = float(partes[i]) if campo == 'sn' else int(partes[i])
        except (IndexError, ValueError):
            f[campo] = 0
    return f


def _escribir_fila(f: dict) -> str:
    return ','.join(f"{f[c]:g}" if c == 'sn' else str(int(f[c])) for c in CAMPOS)


def filas(ficha: dict) -> list:
    """[(temporada, club, fila)] en orden."""
    out = []
    for clave, texto in (ficha.get('filas') or {}).items():
        t, _, club = clave.partition('|')
        out.append((int(t), club, leer_fila(texto)))
    return sorted(out, key=lambda x: x[0])      # estable: el orden en que pasó dentro del año


def marca(codigo: str) -> tuple:
    """"3:liga" → (3, 'liga')."""
    t, _, cod = str(codigo).partition(':')
    return int(t), cod


def resumen(ficha: dict) -> dict:
    """Totales contigo, con la temporada en curso incluida."""
    todas = filas(ficha)
    r = {c: sum(f[c] for _t, _c, f in todas) for c in ('pj', 'g', 'a', 'v', 'sn', 'n', 'cpj', 'cg', 'ca', 'cv')}
    r['nota'] = r['sn'] / r['n'] if r['n'] else 0.0
    r['temporadas'] = len({t for t, _c, _f in todas})
    r['titulos'] = len(ficha.get('tit') or [])
    r['premios'] = len(ficha.get('prem') or [])
    r['crecio'] = int(ficha.get('mmax', 0) or 0) - int(ficha.get('m0', 0) or 0)
    sale = ficha.get('sale')
    r['venta'] = int(sale[2]) if sale and sale[3] == 'venta' else 0
    r['sigue'] = sale is None
    r['clubes'] = sorted({c for _t, c, _f in todas})
    return r


def jugadores(estado: dict) -> list:
    """[(clave, ficha, resumen)] de todos los que has tenido."""
    album = sincronizar(estado)
    return [(k, f, resumen(f)) for k, f in album['jugadores'].items()]


def hay_historia(lista: list) -> bool:
    """¿Ya pasó algo digno de un álbum?"""
    return any(r['pj'] or r['titulos'] or not r['sigue'] for _k, _f, r in lista)


def temporadas_con_partidos(lista: list) -> list:
    return sorted({t for _k, f, _r in lista for t, _c, fila in filas(f) if fila['pj']})


ONCE = (('POR', 1), ('DEF', 4), ('MED', 3), ('DEL', 3))


def anuario(lista: list, temporada: int) -> tuple:
    """(mejor once {posición: [(clave, ficha, fila)]}, figura) de esa temporada."""
    todos = del_anio(lista, temporada)
    return {pos: [x for x in todos if x[1]['pos'] == pos][:n] for pos, n in ONCE}, (todos[0] if todos else None)


def del_anio(lista: list, temporada: int) -> list:
    """[(clave, ficha, fila)] de los que jugaron contigo esa temporada, del mejor al peor."""
    out = []
    for k, ficha, _r in lista:
        partes = [f for t, _c, f in filas(ficha) if t == temporada]
        if not partes:
            continue
        f = {c: sum(p[c] for p in partes) for c in ('pj', 'g', 'a', 'v', 'sn', 'n')}
        if not f['pj']:
            continue
        f['nota'] = f['sn'] / f['n'] if f['n'] else 0.0
        f['puntos'] = f['nota'] * min(f['pj'], 20) / 2 + f['g'] * .5 + f['a'] * .3 + f['v'] * .3
        out.append((k, ficha, f))
    return sorted(out, key=lambda x: -x[2]['puntos'])


def campana(estado: dict, lista: list, temporada: int) -> dict:
    """Cómo te fue ese año: club, puesto, puntos, goles, títulos y objetivo. Lo que no conste va en None."""
    titulos = sorted({cod for _k, f, _r in lista for t, cod in map(marca, f.get('tit') or []) if t == temporada})
    c = {'club': '', 'pos': None, 'pts': None, 'gf': 0, 'gc': 0, 'titulos': titulos, 'objetivo': ''}
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    if temporada == _temporada(estado) and mi is not None:
        orden = sorted(getattr(liga, 'equipos', None) or [], key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
        pos = next((i for i, e in enumerate(orden, 1) if e is mi), None)
        return dict(c, club=mi.nombre, pos=pos if mi.pj else None, pts=mi.puntos, gf=mi.gf, gc=mi.gc)
    h = next((h for h in reversed(estado.get('historial') or [])
              if isinstance(h, dict) and int(h.get('temporada', 0) or 0) == temporada), None)
    if h is None:
        clubes = [club for _k, f, _r in lista for t, club, _f in filas(f) if t == temporada]
        return dict(c, club=max(set(clubes), key=clubes.count) if clubes else '')
    res = str(h.get('objetivo_resultado') or '')
    objetivo = {'superado': "Objetivo superado", 'cumplido': "Objetivo cumplido", 'fallado': "Objetivo sin cumplir"}.get(res, '')
    if h.get('despedido') or h.get('se_fue'):
        objetivo = "Te despidieron al final" if h.get('despedido') else "Te fuiste a otro club"
    return dict(c, club=str(h.get('equipo') or ''), pos=h.get('pos') or h.get('posicion'), pts=h.get('pts', h.get('puntos')),
                gf=h.get('gf', 0), gc=h.get('gc', 0), objetivo=objetivo)


def movimientos(lista: list, temporada: int) -> tuple:
    """(fichas que llegaron, fichas que se fueron) esa temporada; lo más caro primero."""
    llegan = [f for _k, f, _r in lista if f.get('llega') == temporada and f.get('como') != 'estaba']
    salen = [f for _k, f, _r in lista if f.get('sale') and f['sale'][0] == temporada]
    return sorted(llegan, key=lambda f: -int(f.get('precio') or 0)), sorted(salen, key=lambda f: -int(f['sale'][2] or 0))


def plata(monto: int) -> str:
    m = int(monto or 0)
    return f"${m / 1_000_000:.1f}M" if m >= 1_000_000 else f"${m / 1000:.0f}K"


def frase(ficha: dict, r: dict) -> str:
    """Una línea corta según su historia."""
    m0, mult, sale = ficha.get('m0', 0), ficha.get('mult', 0), ficha.get('sale')
    motivo = sale[3] if sale else ''
    sube = mult - m0
    if ficha.get('como') == 'cantera' and sube >= 8:
        return f"Llegó de la cantera con {m0}. {'Hoy es' if r['sigue'] else 'Se fue hecho'} un {mult}."
    if motivo == 'retiro':
        return "Colgó los guayos en tu vestuario. Se pide minuto de aplausos."
    if motivo == 'venta' and ficha.get('como') == 'fichaje' and r['venta'] > ficha.get('precio', 0) > 0:
        return f"Entró por {plata(ficha['precio'])} y salió por {plata(r['venta'])}. El contador lo abraza."
    if motivo == 'venta' and ficha.get('como') == 'fichaje' and 0 < r['venta'] < ficha.get('precio', 0):
        return f"Costó {plata(ficha['precio'])}, se fue por {plata(r['venta'])}. De eso no se habla."
    if r['g'] >= 40:
        return f"{r['g']} goles contigo. Las redes piden descanso."
    if sube >= 10:
        return f"Llegó con {m0} y llegó a {mult}. Eso es escuela, míster."
    if ficha.get('prem'):
        t, cod = marca(ficha['prem'][-1])
        return f"{NOMBRE_PREMIO.get(cod, cod)} vistiendo tu camiseta. Casi nada."
    if r['titulos'] >= 3:
        return f"{r['titulos']} títulos contigo. Ya pide vitrina propia."
    if sube <= -5:
        return f"Llegó con {m0}, va en {mult}. Los años no perdonan."
    if not r['pj']:
        return "Todavía no pisa la cancha. Paciencia." if r['sigue'] else "Calentó el banco con una constancia admirable."
    if ficha.get('como') == 'prestamo':
        return "Vino prestado y dejó el casillero ordenado."
    return f"{r['pj']} partidos sin hacer escándalo. Se agradece."


def como_llego(ficha: dict) -> str:
    como, origen = ficha.get('como'), ficha.get('origen') or ''
    if como == 'fichaje':
        return f"Fichado de {origen} por {plata(ficha.get('precio'))}" if origen else "Fichado"
    return {'libre': "Llegó libre", 'cantera': "De la cantera", 'relevo': "Relevo generacional",
            'prestamo': f"Préstamo de {origen}".strip(), 'estaba': "Ya estaba en el club"}.get(como, "Ya estaba")


def como_se_fue(ficha: dict) -> str:
    sale = ficha.get('sale')
    if not sale:
        return "Sigue contigo"
    _t, destino, monto, motivo = sale
    return {'venta': f"Vendido a {destino} por {plata(monto)}", 'libre': "Quedó libre", 'retiro': "Se retiró",
            'cedido': f"Cedido a {destino}", 'fin_prestamo': f"Volvió a {destino}",
            'dt': "Te fuiste tú del club"}.get(motivo, f"Se fue a {destino}" if destino != '?' else "Se fue")
