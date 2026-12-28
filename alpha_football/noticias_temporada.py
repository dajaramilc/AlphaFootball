# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Noticias que cuentan cómo va la temporada (v0.6.0.3).

Rachas, crisis, cambios de líder, el partido de la fecha, murallas, goleadores, regresos, sanciones, revelaciones y
veteranos. `generar(estado, rng)` lo llama noticias_gen.generar_jornada. Todo sale del calendario, la tabla y las cifras de
los jugadores: nunca se inventa un dato. Salen como mucho MAX_POR_JORNADA por fecha y las tuyas van primero. La memoria está en
`datos_carrera['noticias_gen']['temporada']`.
"""
from __future__ import annotations

import logging

from alpha_football import noticias as N
from alpha_football import noticias_gen as G

logger = logging.getLogger(__name__)

MAX_POR_JORNADA = 3
MAX_VISTAS = 400
HITOS_RACHA = (5, 7, 9, 12, 15, 18, 22, 26, 30)     # victorias seguidas que son noticia
HITOS_CRISIS = (4, 6, 8, 10, 13)                    # derrotas seguidas
HITOS_MURALLA = (4, 6, 8, 10)                       # partidos seguidos sin recibir goles
RACHA_LEJOS = 7                                     # de las otras primeras, solo las rachas así de largas
OVR_TUYO, OVR_LIGA = 72, 80                         # quién es noticia en tu club y en el resto de tu liga
LESION_LARGA = 30

REMATES = {                                         # la última frase, que cambia de una noticia a otra
    'racha': ("En el vestuario nadie se cambia las medias, por si acaso.", "El utilero jura que es por el detergente.",
              "Los rivales ya preguntan si se puede aplazar.", "El técnico pide calma y sonríe como quien no la tiene.",
              "En la ciudad ya hay quien compró la pintura para el mural."),
    'crisis': ("La gente ya no pide explicaciones: pide milagros.", "El bus llega cada vez más tarde, a propósito.",
               "El grupo de la hinchada cambió de nombre y no se puede publicar.", "En la directiva nadie contesta el teléfono.",
               "Ganan los sorteos de cancha, eso sí."),
    'muralla': ("{p} ya no saluda a los delanteros: les cobra peaje.", "{p} pidió una silla para el segundo tiempo.",
                "Los guantes de {p} van camino al museo.", "A {p} lo despiertan solo para los saques de meta.",
                "Los delanteros rivales piden ver a {p} en fotos, para acostumbrarse."),
    'lider': ("mira a todos desde arriba.", "ya le tomó foto a la tabla.", "duerme en la cima, con un ojo abierto.",
              "manda, y no piensa pedir permiso.", "se sube al trono y lo encuentra tibio."),
    'baja': ("dice que no le importa. Le importa.", "promete volver pronto.", "culpa al calendario.", "prefiere no mirar la tabla."),
    'previa': ("Compra crispetas.", "Se recomienda no hacer planes.", "El que parpadee se lo pierde.", "Nadie va a jugar a empatar. Bueno, uno sí.",
               "Las gradas ya no tienen ni puesto para el paraguas."),
    'revelacion': ("Nadie los invitó a la fiesta y ya están escogiendo la música.", "Los grandes ya preguntan cuánto valen sus jugadores.",
                   "En pretemporada los daban por descendidos.", "Los comentaristas todavía practican cómo se pronuncia el once."),
    'goleador': ("Los defensas ya sueñan con él.", "El balón le pide autógrafos.", "Patea hasta los penales del vecino.",
                 "Dice que el secreto es pegarle. Gracias, crack."),
    'regreso': ("El médico le pidió calma; él entendió «titular el domingo».", "Volvió con ganas y con tres kilos de series vistas.",
                "La camilla lo va a extrañar.", "El fisioterapeuta lloró en la despedida."),
    'sancion': ("Dice que fue sin querer. El árbitro también.", "Verá el partido desde la grada, con cara de no haber sido.",
                "Pidió ver la repetición; mejor no la hubiera pedido.", "Va a tener tiempo para leer el reglamento.",
                "Su técnico prefirió no opinar. Muy fuerte, pero prefirió no opinar."),
    'veterano': ("Los jóvenes le piden consejos; él les pide que corran.", "Se retira cada verano y vuelve cada agosto.",
                 "Debutó cuando el césped era en blanco y negro.", "La rodilla protesta; él no le contesta."),
}


def _remate(estado: dict, tipo: str, rng) -> str:
    """Una frase al azar que no haya salido en las últimas noticias."""
    recientes = ' '.join(n['cuerpo'] for n in N.lista(estado)[:40])
    libres = [f for f in REMATES[tipo] if f.split('{p}')[-1].strip() not in recientes]
    return rng.choice(libres or REMATES[tipo])


def _memoria(estado: dict) -> dict:
    m = G._memoria(estado).setdefault('temporada', {})
    m.setdefault('vistas', [])
    m.setdefault('lider', [])           # [temporada, id del líder]
    m.setdefault('goleador', [])        # [temporada, "<club>:<jugador>"]
    m.setdefault('lesionados', {})      # "<club>:<jugador>" -> días que le vimos como máximo
    return m


def _nueva(m: dict, clave: str) -> bool:
    if clave in m['vistas']:
        return False
    m['vistas'].append(clave)
    del m['vistas'][:-MAX_VISTAS]
    return True


def _rachas(liga) -> dict:
    """{id del club: (victorias, derrotas, vallas en cero) seguidas hasta hoy}."""
    out, cerrado = {e.id: [0, 0, 0] for e in liga.equipos}, {e.id: [False] * 3 for e in liga.equipos}
    for p in sorted((p for p in liga.calendario if p.jugado and p.goles_local is not None), key=lambda p: -p.jornada):
        for eid, gf, gc in ((p.local_id, p.goles_local, p.goles_visitante), (p.visitante_id, p.goles_visitante, p.goles_local)):
            if eid in out:
                for i, sigue in enumerate((gf > gc, gf < gc, gc == 0)):
                    cerrado[eid][i] = cerrado[eid][i] or not sigue
                    out[eid][i] += not cerrado[eid][i]
    return out


def _tabla(liga) -> list:
    return sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)


def _figura(eq):
    return max(eq.jugadores, key=lambda j: j.overall, default=None)


def _arquero(eq):
    return max((j for j in eq.jugadores if j.posicion == 'POR'), key=lambda j: (j.partidos_jugados, j.overall), default=None)


def _de_rachas(estado, m, rng):
    mi, t = estado['mi_equipo'], estado.get('temporada', 1)
    for liga, tuya in G._ligas(estado):
        if not tuya and int(getattr(liga, 'division', 1) or 1) != 1:
            continue
        for eid, (g, p, cero) in _rachas(liga).items():
            eq = next(e for e in liga.equipos if e.id == eid)
            peso = 10 if eq.id == mi.id else 4 if tuya else 1
            base = f"{t}:{liga.tipo}:{getattr(liga, 'division', 1)}:{eid}:{G._ultima_jugada(liga)}"
            puesto = f"Va {G._posicion(liga, eq)}.º en {liga.nombre}."
            if g in HITOS_RACHA and (tuya or g >= RACHA_LEJOS):
                fig = _figura(eq)
                yield peso + g / 10, f"racha:{base}", 'racha', rng.choice((
                    (f"{eq.nombre} no para: {g} victorias seguidas", f"{eq.corto}: {g} victorias seguidas"),
                    (f"¿Quién frena a {eq.nombre}? Ya son {g} al hilo", f"¿Quién frena a {eq.corto}?"))), (
                    f"{eq.nombre} ganó sus últimos {g} partidos de liga. {puesto} {_remate(estado, 'racha', rng)}"), \
                    dict(equipos=[eq], jugadores=[fig] if fig else [], dato=g, importancia=4 if peso == 10 or g >= 9 else 3)
            if p in HITOS_CRISIS and (tuya or p >= RACHA_LEJOS):
                yield peso + p / 10, f"crisis:{base}", 'crisis', rng.choice((
                    (f"Crisis en {eq.nombre}: {p} derrotas seguidas", f"Crisis en {eq.corto}: {p} derrotas"),
                    (f"{eq.nombre} toca fondo y sigue cavando", f"{eq.corto} toca fondo"))), (
                    f"{eq.nombre} perdió sus últimos {p} partidos de liga. {puesto} {_remate(estado, 'crisis', rng)}"), \
                    dict(equipos=[eq], dato=p, importancia=4 if peso == 10 else 3)
            if cero in HITOS_MURALLA and tuya:
                por = _arquero(eq)
                if por is not None:
                    yield peso + cero / 10, f"muralla:{base}", 'muralla', (
                        f"Nadie le hace un gol a {eq.nombre}: {cero} partidos en cero", f"{eq.corto}: {cero} partidos sin recibir goles"), (
                        f"{eq.nombre} lleva {cero} partidos seguidos con el arco en cero. {_remate(estado, 'muralla', rng).format(p=G._nombre(por))}"), \
                        dict(equipos=[eq], jugadores=[por], dato=cero, importancia=4 if peso == 10 else 3)


def _de_la_tabla(estado, m, rng):
    liga, mi, t = estado['liga'], estado['mi_equipo'], estado.get('temporada', 1)
    j, tabla = G._ultima_jugada(liga), _tabla(liga)
    lider = tabla[0]
    antes, m['lider'] = m['lider'], [t, lider.id]
    if j >= 4 and len(antes) == 2 and antes[0] == t and antes[1] != lider.id:
        bajado = next((e for e in tabla if e.id == antes[1]), None)
        yield (10 if mi in (lider, bajado) else 5), f"lider:{t}:{j}", 'lider', (
            f"{lider.nombre} es el nuevo líder de {liga.nombre}", f"{lider.nombre} es el nuevo líder", f"{lider.corto}, nuevo líder"), (
            f"Con {lider.puntos} puntos después de {j} fechas, {lider.nombre} {_remate(estado, 'lider', rng)}"
            + (f" {bajado.nombre} baja al puesto {tabla.index(bajado) + 1} y {_remate(estado, 'baja', rng)}" if bajado else "")), \
            dict(equipos=[lider] + ([bajado] if bajado else []), importancia=5 if lider is mi else 4)
    pendientes = [p.jornada for p in liga.calendario if not p.jugado]
    if j >= 6 and pendientes:
        prox, arriba = min(pendientes), {e.id: i + 1 for i, e in enumerate(tabla[:4])}
        cruces = [p for p in liga.calendario if p.jornada == prox and not p.jugado and p.local_id in arriba and p.visitante_id in arriba]
        if cruces:
            p = min(cruces, key=lambda p: arriba[p.local_id] + arriba[p.visitante_id])
            a, b = (next(e for e in tabla if e.id == x) for x in (p.local_id, p.visitante_id))
            dif = abs(a.puntos - b.puntos)
            yield (9 if mi in (a, b) else 4), f"fecha:{t}:{prox}", 'previa', (
                f"El partido de la fecha: {a.nombre} contra {b.nombre}", f"Partidazo: {a.nombre} contra {b.nombre}", f"Partidazo: {a.corto} contra {b.corto}"), (
                f"Jornada {prox} de {liga.nombre}: el {arriba[a.id]}.º recibe al {arriba[b.id]}.º. "
                + ("Llegan igualados en puntos." if not dif else f"Los separa{'n' if dif > 1 else ''} {dif} punto{'s' if dif > 1 else ''}.")
                + f" {_remate(estado, 'previa', rng)}"), dict(equipos=[a, b], importancia=4 if mi in (a, b) else 3)
    if j >= 8 and j % 6 == 2:
        nivel = sorted(liga.equipos, key=G._nivel, reverse=True)
        saltos = [(nivel.index(e) - i, e, i + 1) for i, e in enumerate(tabla[:6])]
        salto, eq, puesto = max(saltos, key=lambda x: x[0])
        if salto >= 5:
            fig = _figura(eq)
            yield (9 if eq is mi else 3), f"revelacion:{t}:{eq.id}", 'revelacion', (
                f"{eq.nombre}, la revelación de {liga.nombre}", f"{eq.nombre} es la revelación", f"{eq.corto} es la revelación"), (
                f"Por plantilla es el {nivel.index(eq) + 1}.º de la liga; por puntos va {puesto}.º. {_remate(estado, 'revelacion', rng)}"), \
                dict(equipos=[eq], jugadores=[fig] if fig else [], importancia=4 if eq is mi else 3)


def _de_jugadores(estado, m, rng):
    from alpha_football.estatus import media_prensa
    liga, mi, t = estado['liga'], estado['mi_equipo'], estado.get('temporada', 1)
    j, todos = G._ultima_jugada(liga), list(G._jugadores(liga))
    # el que manda en la tabla de goleadores
    orden = sorted(todos, key=lambda x: x[1].goles_liga, reverse=True)
    if len(orden) > 1 and orden[0][1].goles_liga > orden[1][1].goles_liga:
        eq, g = orden[0]
        clave = G._clave_j(eq, g)
        antes = m['goleador']
        if g.goles_liga >= 6 and antes != [t, clave]:
            m['goleador'] = [t, clave]
            yield (9 if eq is mi else 4), f"goleador:{t}:{clave}:{g.goles_liga}", 'goleador', (
                f"{G._nombre(g)} manda entre los goleadores", f"{G._nombre(g)}, el goleador", "Nuevo goleador de la liga"), (
                f"Con {g.goles_liga} goles, {G._nombre(g)} ({eq.nombre}) queda solo en la cima de {liga.nombre}. Lo persigue "
                f"{G._nombre(orden[1][1])}, con {orden[1][1].goles_liga}. {_remate(estado, 'goleador', rng)}"), dict(equipos=[eq], jugadores=[g], dato=g.goles_liga, importancia=4 if eq is mi else 3)
    vistos = set()
    for eq, p in todos:
        clave, minimo = G._clave_j(eq, p), OVR_TUYO if eq is mi else OVR_LIGA
        peso = (8 if eq is mi else 3) + p.overall / 100
        dias = int(p.lesion_dias or 0)
        vistos.add(clave)
        if dias > 0:
            m['lesionados'][clave] = max(dias, int(m['lesionados'].get(clave, 0) or 0))
        elif m['lesionados'].pop(clave, 0) >= LESION_LARGA and media_prensa(p) >= minimo:
            yield peso, f"regreso:{t}:{j}:{clave}", 'regreso', (
                f"{G._nombre(p)} está de vuelta", "Vuelve una figura"), (
                f"{G._nombre(p)} ({eq.nombre}) recibió el alta y ya puede jugar. {_remate(estado, 'regreso', rng)}"), \
                dict(equipos=[eq], jugadores=[p], importancia=4 if eq is mi else 3)
        s = int(p.partidos_sancion or 0)
        if s > 0 and media_prensa(p) >= minimo:
            yield peso, f"sancion:{t}:{j // 4}:{clave}", 'sancion', (
                f"{G._nombre(p)}, suspendido {s} partido{'s' if s > 1 else ''}", f"{G._nombre(p)}, suspendido", "Figura suspendida"), (
                f"{G._nombre(p)} ({eq.nombre}, media {p.overall}) se pierde {'el próximo partido' if s == 1 else f'los próximos {s} partidos'} de liga. "
                + _remate(estado, 'sancion', rng)), dict(equipos=[eq], jugadores=[p], importancia=4 if eq is mi else 3)
    for clave in [c for c in m['lesionados'] if c not in vistos]:       # ya no juega en esta liga
        del m['lesionados'][clave]
    if j >= 7 and j % 7 == 0:
        viejos = [(eq, p) for eq, p in todos if p.edad >= 34 and (p.goles_liga >= 5 or (p.partidos_jugados >= 6 and p.promedio_nota >= 7.2))
                  and f"veterano:{t}:{G._clave_j(eq, p)}" not in m['vistas']]
        if viejos:
            eq, p = max(viejos, key=lambda x: (x[0] is mi, media_prensa(x[1]) > x[1].overall, x[1].edad, x[1].promedio_nota))
            cifras = f"{p.goles_liga} goles" if p.goles_liga >= 5 else f"una nota media de {p.promedio_nota:.1f}".replace('.', ',')
            yield (7 if eq is mi else 3), f"veterano:{t}:{G._clave_j(eq, p)}", 'veterano', (
                f"A los {p.edad}, {G._nombre(p)} sigue dando cátedra", f"{G._nombre(p)}, {p.edad} años de clase"), (
                f"{G._nombre(p)} ({eq.nombre}) lleva {cifras} en la liga con {p.edad} años. {_remate(estado, 'veterano', rng)}"), \
                dict(equipos=[eq], jugadores=[p], dato=p.edad, importancia=3)


def _del_tamano(estado, m, rng):
    """Desde la mitad de la temporada: si el club va camino de cambiar de escalón (crecimiento.py)."""
    from alpha_football import crecimiento as CR
    liga, mi, t = estado['liga'], estado['mi_equipo'], estado.get('temporada', 1)
    i = CR.info(estado)
    if G._ultima_jugada(liga) < int(liga.num_jornadas) // 2 or i is None:
        return
    va = CR.escalon_de(i['va'])
    if va == i['escalon']:
        return
    sube, nombre = va > i['escalon'], CR.nombre_escalon(va).lower()
    yield 8, f"tamano:{t}:{va}", 'escalon', (
        (f"{mi.nombre} va camino de ser un club {nombre}", f"{mi.corto}, camino de ser {nombre}") if sube else
        (f"{mi.nombre} puede dejar de ser {i['nombre'].lower()}", f"{mi.corto} se puede achicar")), (
        "Obras, gente en la tribuna y cuentas claras: si la temporada cierra así, el club sube un escalón." if sube else
        f"Lo que más pesa hoy: {CR.NOMBRE[i['flojo']].lower()}. Si nada cambia de aquí al final, el club baja un escalón."), \
        dict(equipos=[mi], importancia=4, categoria='ascenso' if sube else 'crisis')


def generar(estado: dict, rng) -> int:
    m, posibles = _memoria(estado), []
    for fuente in (_de_rachas, _de_la_tabla, _de_jugadores, _del_tamano):
        try:
            posibles += [x for x in fuente(estado, m, rng) if x[1] not in m['vistas']]
        except Exception as e:
            logger.error(f"noticias_temporada.{fuente.__name__}: {e}", exc_info=True)
    elegidas, tipos = [], set()
    for x in sorted(posibles, key=lambda x: -x[0]):          # una de cada tipo, que varíen
        if x[2] not in tipos and len(elegidas) < MAX_POR_JORNADA:
            tipos.add(x[2])
            elegidas.append(x)
    for _peso, clave, tipo, titulares, cuerpo, kw in reversed(elegidas):       # la más importante se publica de última y queda arriba
        if _nueva(m, clave):
            N.publicar(estado, tipo, N.titular(*titulares), cuerpo, clave=clave, **kw)
    return len(elegidas)
