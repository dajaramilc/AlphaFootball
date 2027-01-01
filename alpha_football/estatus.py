# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL ESTATUS DE UN JUGADOR
Tres cosas que se sacan de lo que el jugador es y de lo que va haciendo, iguales para todos los clubes. Sin UI.

- Fama (0-100): lo conocido que es en el mundo. Media, tamaño de su club y goles de la temporada, hasta 91. De ahí para arriba solo
  están las leyendas, y eso lo da la historia.
- Historia (`legado`, 0-100, se guarda en el jugador): lo que hizo en su carrera. Nunca baja, y su fama nunca queda por debajo de ella.
  Unos pocos ya llegan con ella hecha (HISTORICOS); los demás la suman al cerrar cada temporada siendo famosos, con goles, títulos y
  Balones de Oro. Cualquiera puede llegar a leyenda; a una estrella joven le cuesta ocho o diez temporadas en la cima.
- Cariño (0-100): cuánto lo quiere la hinchada de su club. Lo que pesa en el plantel, cómo viene jugando, la cinta, los años, si es
  de la casa... y si anda pidiendo irse.
- Camisetas: las que vende al año con su nombre. Salen del ingreso por camisetas de su club, repartido por fama y cariño.

Repercute en la venta de camisetas (`tiron`: una estrella mundial la dispara, más cuanto más chico es el club), en los pases
(`por_pase`: fichar a un famoso ilusiona a la hinchada, vender a un ídolo la enfada) y en a qué club va cada uno (voluntad.py).
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any, Optional

logger = logging.getLogger(__name__)

MAX_NUEVAS = 3                                    # noticias de «ya es leyenda» por cierre
PRECIO = 90                                       # lo que le queda al club por camiseta ($)
LEYENDA, TOPE_VIVO = 92, 91                     # más de 91 solo se llega con la historia
FAMA = ((LEYENDA, "Leyenda mundial"), (78, "Crack"), (64, "Estrella"), (48, "Conocido"), (30, "De la casa"), (0, "Poco conocido"))
CARINO = ((74, "Intocable"), (58, "Querido"), (44, "Aplaudido"), (26, "Indiferente"), (0, "Resistido"))
TIRON = {'DEL': 1.3, 'MED': 1.1, 'DEF': 0.8, 'POR': 0.7}
FAMA_VENDE = 60                                   # desde ahí, su llegada se nota en la tienda
ORO_HISTORIA, TOPE_TIRON = 10, 2.5
IDOLO, POP_IDOLO, HINCHADA_IDOLO = 74, -6.0, -1.0


ESTRELLA, GRANDE = 78, 84                         # GRANDE: desde esta historia ya es un mito, aunque no sea leyenda mundial
HISTORICOS = {                                    # por el nombre real de su ficha de aspecto, que sigue al jugador si lo renombran
    'Lionel Messi': 99, 'Cristiano Ronaldo': 99, 'Neymar': 97, 'Luis Suárez': 90, 'Luka Modrić': 90, 'Robert Lewandowski': 90,
    'Kevin De Bruyne': 88, 'Mohamed Salah': 88, 'Manuel Neuer': 86, 'Antoine Griezmann': 85, 'Harry Kane': 85, 'Ángel Di María': 85,
    'James Rodríguez': 84, 'Radamel Falcao': 84, 'Thiago Silva': 82, 'Edinson Cavani': 82, 'Thomas Müller': 82, 'Virgil van Dijk': 82,
    'Thibaut Courtois': 82, 'Son Heung-min': 82, 'Casemiro': 80, 'Sadio Mané': 80, 'Alexis Sánchez': 80, 'Dani Carvajal': 80,
    'Marco Reus': 78, 'David De Gea': 76, 'Olivier Giroud': 76, 'Hulk': 76, 'Edin Džeko': 76, 'Paulo Dybala': 75, 'David Ospina': 75,
    'Kyle Walker': 74, 'Marquinhos': 74, 'Isco': 74, 'Philippe Coutinho': 74, 'Mario Götze': 74, 'Koke': 72, 'Diego Costa': 72,
    'Christian Eriksen': 72, 'Dimitri Payet': 72, 'Romelu Lukaku': 72, 'Marc-André ter Stegen': 72, 'Jan Oblak': 72, 'Jorginho': 70,
    'Ciro Immobile': 70, 'Iago Aspas': 70, 'Kalidou Koulibaly': 70, 'César Azpilicueta': 70, 'Carlos Bacca': 68,
}


def _nivel(tabla: tuple, v: float) -> str:
    return next(t for desde, t in tabla if v >= desde)


def texto_fama(v: float, historia_: float = 0) -> str:
    if GRANDE <= historia_ and v < LEYENDA:
        return "Mito"
    return _nivel(FAMA, v)


def trato(x: Any, equipo: Any = None, estado: Optional[dict] = None, ap: Optional[dict] = None) -> str:
    """Cómo lo nombra la prensa: "la leyenda mundial", "el mito", "el crack" o ''. `x`: un jugador o un técnico
    (dict): el que fue leyenda en la cancha lo sigue siendo en el banquillo."""
    if isinstance(x, dict):
        h = max(float(x.get('huella', 0) or 0), _historico(str(x.get('nombre', '')), '')) if x.get('ex_jugador') else 0
        return "" if h < GRANDE else "la leyenda mundial" if h >= LEYENDA else "el mito"
    if not hasattr(x, 'overall'):
        return ""
    h = historia(x)
    if h >= GRANDE:
        return "la leyenda mundial" if h >= LEYENDA else "el mito"
    return "el crack" if fama(x, equipo, estado, ap) >= ESTRELLA else ""


def en_corto(t: str) -> str:
    """El trato que cabe en un titular; '' si no es de los grandes de la historia."""
    return "la leyenda" if 'leyenda' in t else "el mito" if 'mito' in t else ''


def media_prensa(j: Any) -> int:
    """La media con la que la prensa decide si es noticia: una leyenda lo es aunque ya no juegue como antes."""
    h = historia(j)
    return max(int(j.overall), 91 if h >= LEYENDA else 86 if h >= GRANDE else 0)


def texto_carino(v: float) -> str:
    return _nivel(CARINO, v)


def _limitar(v: float) -> int:
    return int(round(max(0.0, min(100.0, v))))


def _apuntes(estado: Optional[dict]) -> dict:
    """Lo que hay que buscar en la partida una sola vez: {'oro': {nombre: Balones de Oro}, 'copa': goles de copa}."""
    from alpha_football.competiciones import goles_copa
    out: dict = {}
    for p in ((estado or {}).get('datos_carrera') or {}).get('balon_oro') or []:
        g = p.get('ganador') if isinstance(p, dict) else None
        if isinstance(g, dict) and g.get('nombre'):
            out[g['nombre']] = out.get(g['nombre'], 0) + 1
    return {'oro': out, 'copa': goles_copa(estado) if (estado or {}).get('mi_equipo') is not None else {}}


def _goles(j: Any, equipo: Any, ap: dict) -> int:
    from alpha_football.competiciones import goles_totales
    return int(goles_totales({}, j, getattr(equipo, 'nombre', ''), ap['copa']) or 0)


def _por_media(media: int) -> float:
    return (max(0, media - 55) / 40) ** 1.5 * 80


def _llave(t: Any) -> str:
    from alpha_football.aspecto import normal
    return normal(t)


@lru_cache(maxsize=1)
def _historicos() -> dict:
    return {_llave(k): v for k, v in HISTORICOS.items()}


@lru_cache(maxsize=16384)
def _historico(nombre: str, cara: str) -> int:
    from alpha_football.aspecto import FICHAS
    real = (FICHAS.get(_llave(nombre)) or FICHAS.get(cara) or {}).get('real')
    return _historicos().get(_llave(real), 0) if real else 0


def historia(j: Any) -> float:
    """Su lugar en la historia (0-100). El que nunca cerró una temporada en la partida lo trae de su media y su edad."""
    try:
        guardada = float(getattr(j, 'legado', 0) or 0)
    except (TypeError, ValueError):
        guardada = 0.0
    if getattr(j, 'legado_fijo', False):
        return guardada
    if not guardada:
        media, edad = _por_media(int(j.overall)), int(j.edad)
        guardada = max(0.0, min(70.0, (media - 45) * 1.2 + max(0, edad - 20) * 1.5)) if media > 45 else 0.0
    return max(guardada, float(_historico(j.nombre_completo, getattr(j, 'cara', '') or '')))


def renombre_normal(media: int) -> float:
    """La fama que da por sí sola esa media, en un club mediano."""
    return _por_media(int(media)) + 6


def renombre(j: Any) -> float:
    """Su fama sin mirar club ni temporada: barata, para decidir a qué clubes escucha (voluntad.py)."""
    return min(100.0, max(renombre_normal(j.overall), historia(j)))


def fama(j: Any, equipo: Any = None, estado: Optional[dict] = None, ap: Optional[dict] = None) -> int:
    from alpha_football.crecimiento import tamano
    ap = ap or _apuntes(estado)
    base = _por_media(int(j.overall))
    club = tamano(equipo) * 0.12 if equipo is not None else 0
    temporada = min(8.0, _goles(j, equipo, ap) * 0.35 + int(getattr(j, 'asistencias', 0) or 0) * 0.2)
    from alpha_football import fantasia
    temporada += fantasia.fama(j)
    promesa = 4 if int(j.edad) <= 21 and int(j.overall) >= 76 else 0
    oro = 8 * min(2, ap['oro'].get(j.nombre_completo, 0))
    return _limitar(max(min(TOPE_VIVO, base + club + temporada + promesa + oro), historia(j)))


def carino(j: Any, equipo: Any, estado: Optional[dict] = None, _fama: Optional[int] = None, _capitan: Any = None,
           ap: Optional[dict] = None) -> int:
    js = list(getattr(equipo, 'jugadores', None) or [])
    if not any(x is j for x in js):                # al que se acaba de ir se le mide como si siguiera
        js.append(j)
    ap = ap or _apuntes(estado)
    if _capitan is None:
        from alpha_football import capitan
        _capitan = capitan.de(equipo)
    delante = sum(1 for x in js if x is not j and int(x.overall) > int(j.overall))
    v = 22 + 20 * (1 - delante / len(js)) + 0.15 * (fama(j, equipo, estado, ap) if _fama is None else _fama)
    pj = int(getattr(j, 'partidos_jugados', 0) or 0)
    if pj:
        v += max(-12.0, min(15.0, (float(getattr(j, 'promedio_nota', 0) or 0) - 6.4) * 12)) * min(1.0, pj / 8)
    v += min(12.0, _goles(j, equipo, ap) * 0.8 + int(getattr(j, 'asistencias', 0) or 0) * 0.4)
    from alpha_football import fantasia
    v += fantasia.carino(j)
    if (getattr(j, 'canterano', '') or '') == equipo.nombre:
        v += 12
    if j is _capitan or (getattr(equipo, 'capitan', 0) or 0) == j.id:
        v += 8
    v += min(8.0, int(getattr(j, 'cinta', 0) or 0) / 25)
    llegada = int(getattr(j, 'llegada', 0) or 0)
    v += min(8, 2 * max(0, int((estado or {}).get('temporada', 1) or 1) - llegada)) if llegada else 6
    if getattr(j, 'personalidad', '') == 'polemico':
        v -= 4
    if getattr(j, 'pide_salir', False):
        v -= 25
    elif int(getattr(j, 'moral', 70) or 0) < 40:
        v -= 6
    try:
        extra = int(getattr(j, 'carino_extra', 0) or 0)
    except (TypeError, ValueError):
        extra = 0
    if extra and (getattr(j, 'carino_de', '') or '') == equipo.nombre:
        v += extra
    return _limitar(v)


def consejos(j: Any, equipo: Any, estado: Optional[dict] = None) -> dict:
    """{'fama': [(qué hacer, cuánto suma)], 'carino': [...]}: lo que le falta, de lo que más suma a lo que menos."""
    from alpha_football import capitan, fantasia
    from alpha_football.crecimiento import tamano
    ap = _apuntes(estado)
    goles, pases = _goles(j, equipo, ap), int(getattr(j, 'asistencias', 0) or 0)
    ataca = j.posicion in ('DEL', 'MED')
    media, techo = int(j.overall), int(getattr(j, 'potencial', 0) or 0)
    f = [("ganar el Balón de Oro", 8 if media >= 86 and ap['oro'].get(j.nombre_completo, 0) < 2 else 0),
         ("goles y asistencias", 8 - goles * 0.35 - pases * 0.2 if ataca else 0),
         ("jugadas de fantasía que salgan", fantasia.TOPE_FAMA - fantasia.fama(j) if fantasia.gusto(j) >= .15 else 0),
         ("fichar por un club más grande" if equipo is not None else "encontrar club", 12 - (tamano(equipo) * 0.12 if equipo is not None else 0)),
         ("subir un punto de media", _por_media(media + 1) - _por_media(media) if not techo or techo > media else 0)]
    c = []
    if equipo is not None and any(x is j for x in equipo.jugadores):
        pj, nota = int(getattr(j, 'partidos_jugados', 0) or 0), float(getattr(j, 'promedio_nota', 0) or 0)
        lleva = max(-12.0, min(15.0, (nota - 6.4) * 12)) * min(1.0, pj / 8) if pj else 0
        c = [("dejar de pedir la salida", 25 if getattr(j, 'pide_salir', False) else 0),
             ("jugar más y bien" if pj < 8 else "notas de 7,5 para arriba", 13 - lleva),
             ("goles y asistencias", 12 - goles * 0.8 - pases * 0.4 if ataca else 0),
             ("jugadas de fantasía que salgan", fantasia.TOPE_CARINO - fantasia.carino(j) if fantasia.gusto(j) >= .15 else 0),
             ("ser el capitán", 8 if capitan.de(equipo) is not j else 0),
             ("estar más contento", 6 if int(getattr(j, 'moral', 70) or 0) < 40 and not getattr(j, 'pide_salir', False) else 0)]
    if historia(j) < LEYENDA and renombre(j) >= 60:
        f.append(("cada temporada en la cima suma historia", 1))
    return {k: sorted(((t, int(round(n))) for t, n in v if round(n) >= 1), key=lambda x: -x[1]) for k, v in (('fama', f), ('carino', c))}


# ════════════════════════════════════════════════════════════ los clubes

def _ligas(estado: Optional[dict]) -> list:
    """[(liga, división)] de la partida, sin repetir."""
    estado, out = estado or {}, []
    for div, clave in ((1, 'primera_division'), (2, 'segunda_division')):
        out += [(lg, div) for lg in (estado.get(clave) or {}).values() if lg is not None]
    lg = estado.get('liga')
    if lg is not None and not any(x is lg for x, _d in out):
        out.append((lg, int(getattr(lg, 'division', 1) or 1)))
    return out


def ingreso_camisetas(estado: Optional[dict], equipo: Any, donde: Optional[tuple] = None) -> int:
    """Lo que entra por camisetas en un año. El tuyo es el mismo número de Finanzas."""
    from alpha_football import finanzas as F
    if estado and equipo is estado.get('mi_equipo'):
        return F.ingreso_anual_camisetas(estado)
    if donde is None:
        donde = next(((lg.tipo, d) for lg, d in _ligas(estado) if any(e is equipo for e in lg.equipos)), ('', 1))
    return int(F.base_ingresos(equipo, *donde) * F.CAMISETAS_FRAC)


def aporte(f: float, equipo: Any) -> float:
    """Cuánto más vende la tienda por tener a uno así de famoso (0.5 = la mitad más). A un club chico le cambia la vida."""
    from alpha_football.crecimiento import tamano
    from alpha_football import reglas
    return max(0.0, f - ESTRELLA) / 20 * (1.35 - tamano(equipo) / 100) * reglas.de('camisetas') / 100


def tiron(estado: Optional[dict], equipo: Any) -> float:
    """El multiplicador de las camisetas por sus cracks (1.0 = ninguna; tope TOPE_TIRON)."""
    ap = _apuntes(estado)
    return min(TOPE_TIRON, 1 + sum(aporte(fama(j, equipo, estado, ap), equipo) for j in getattr(equipo, 'jugadores', None) or []))


def cerrar_temporada(estado: dict, ligas: list, campeones: Any = ()) -> None:
    """Suma a la historia de los que terminan la temporada siendo famosos. Va antes de poner a cero los goles."""
    ap, campeones, nuevas = _apuntes(estado), set(campeones), []
    famosos = estado.setdefault('datos_carrera', {}).setdefault('famosos_cierre', [])   # para contar bien los adioses, ya con los goles en cero
    for lg in ligas:
        tabla = sorted(lg.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
        for eq in lg.equipos:
            gano = eq.nombre in campeones or (eq is tabla[0] and int(getattr(lg, 'division', 1) or 1) == 1)
            for j in eq.jugadores:
                antes, f = historia(j), fama(j, eq, estado, ap)
                if f >= ESTRELLA:
                    famosos.append(j.nombre_completo)
                if not j.legado and not getattr(j, 'legado_fijo', False):
                    antes = min(100.0, antes + ORO_HISTORIA * ap['oro'].get(j.nombre_completo, 0))
                suma = max(0, f - 70) / 4
                if f >= 60:
                    suma += (1.5 if gano else 0) + (1 if _goles(j, eq, ap) >= 20 else 0)
                if antes or suma:
                    era = historia(j)
                    j.legado = round(min(100.0, antes + suma), 1)
                    if j.legado >= GRANDE > era or j.legado >= LEYENDA > era:
                        nuevas.append((j, eq))
    for j, eq in sorted(nuevas, key=lambda x: -x[0].legado)[:MAX_NUEVAS]:
        _ya_es_leyenda(estado, j, eq)


def _ya_es_leyenda(estado: dict, j: Any, eq: Any) -> None:
    try:
        from alpha_football import noticias as N
        que = trato(j)[3:]
        que = f"un {que}" if que == 'mito' else que
        N.publicar(estado, 'record', N.titular(f"{j.nombre_completo} ya es {que}", f"{j.apellido} ya es {que}"),
                   f"A los {j.edad} años, {j.nombre_completo} entra en la historia del fútbol"
                   + (f" con la camiseta de {eq.nombre}" if eq is not None else "") + ". Lo que haga de aquí en adelante ya no lo borra nadie.",
                   importancia=5, equipos=[eq] if eq is not None else [], jugadores=[j], fama='leyenda')
    except Exception as e:
        logger.error(f"No se pudo contar que {j.nombre_completo} ya es leyenda: {e}")


def buscar(estado: dict, nombre: str) -> tuple:
    """(jugador, su club o None) por su nombre completo, en cualquier liga o libre; (None, None) si ya no está."""
    todos = [(j, eq) for lg, _d in _ligas(estado) for eq in lg.equipos for j in eq.jugadores] + [(j, None) for j in estado.get('free_agents_list') or []]
    return next((x for x in todos if x[0].nombre_completo == nombre), (None, None))


def premiar(estado: dict, ganador: dict) -> Any:
    """Un Balón de Oro queda para siempre en su historia. Devuelve al jugador (None si ya no está)."""
    j, eq = buscar(estado, ganador.get('nombre'))
    if j is not None:
        era = historia(j)
        j.legado = round(min(100.0, era + ORO_HISTORIA), 1)
        if j.legado >= GRANDE > era or j.legado >= LEYENDA > era:
            _ya_es_leyenda(estado, j, eq)
    return j


def del_club(estado: Optional[dict], equipo: Any, donde: Optional[tuple] = None, ap: Optional[dict] = None) -> list:
    """[{'j', 'club', 'fama', 'carino', 'camisetas'}] de su plantilla, del que más vende al que menos."""
    js = list(getattr(equipo, 'jugadores', None) or [])
    if not js:
        return []
    from alpha_football import capitan
    cap, ap = capitan.de(equipo), ap or _apuntes(estado)
    filas = []
    for j in js:
        f = fama(j, equipo, estado, ap)
        filas.append({'j': j, 'club': equipo, 'fama': f, 'carino': carino(j, equipo, estado, f, cap, ap)})
    pesos = [((x['fama'] + 8) / 50) ** 2.4 * (x['carino'] + 20) * TIRON.get(x['j'].posicion, 1.0) * (1 + max(0, x['fama'] - 76) / 6)
             for x in filas]
    total = max(0, ingreso_camisetas(estado, equipo, donde)) / PRECIO
    if not (estado and equipo is estado.get('mi_equipo')):      # a los demás los mueven sus figuras; lo tuyo ya trae su popularidad
        figuras = sorted((x['fama'] for x in filas), reverse=True)[:3]
        total *= (sum(figuras) / len(figuras) / 60) ** 2 * min(TOPE_TIRON, 1 + sum(aporte(x['fama'], equipo) for x in filas))
    for x, p in zip(filas, pesos):
        x['camisetas'] = int(total * p / max(0.001, sum(pesos)))
    return sorted(filas, key=lambda x: (-x['camisetas'], -x['fama']))


def del_mundo(estado: Optional[dict]) -> list:
    """Los jugadores de todas las ligas de la partida (varios miles: pídelo una vez y guárdalo)."""
    ap, vistos, out = _apuntes(estado), set(), []
    for lg, d in _ligas(estado):
        for eq in getattr(lg, 'equipos', None) or []:
            if id(eq) not in vistos:
                vistos.add(id(eq))
                out += del_club(estado, eq, (getattr(lg, 'tipo', ''), d), ap)
    return out


def _avisar(estado: dict, j: Any, f: int) -> None:
    from alpha_football import correo, reglas
    if not reglas.de('camisetas'):
        return
    mas = round(100 * aporte(f, estado['mi_equipo']))
    correo.enviar(estado, 'club', f"Locura por {j.nombre_completo}",
                  f"Hay fila en la tienda desde la madrugada. {texto_fama(f, historia(j))}, nada menos. Con {j.apellido} aquí esperamos vender un "
                  f"{max(1, mas)} % más de camisetas, y la hinchada está que no se lo cree.",
                  correo.accion('finanzas_screen', "VER LAS CAMISETAS"))


def por_pase(estado: dict, j: Any, llega: bool) -> float:
    """El cambio en la popularidad de tus camisetas por un pase. Vender a un ídolo además enfada a la hinchada."""
    from alpha_football import crecimiento, finanzas as F
    mi = estado['mi_equipo']
    antes, f = F.popularidad(estado), fama(j, mi, estado)
    if llega and f >= FAMA_VENDE:
        F._cambiar_popularidad(estado, (f - FAMA_VENDE) / 5 + 2)
        if f >= ESTRELLA:
            crecimiento.mover(estado, 'hinchada', (f - 70) / 5, "Llegó una leyenda mundial" if f >= LEYENDA else "Llegó un crack")
            _avisar(estado, j, f)
    elif not llega and carino(j, mi, estado, f) >= IDOLO:
        F._cambiar_popularidad(estado, POP_IDOLO)
        crecimiento.mover(estado, 'hinchada', HINCHADA_IDOLO, "Adiós a un intocable")
    return round(F.popularidad(estado) - antes, 2)
