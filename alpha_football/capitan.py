# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL CAPITÁN
Quién lleva la cinta, qué da y qué pasa cuando cambia de brazo. Sin UI.

- liderazgo(j): de 0 a 100. Ser líder (rasgo o personalidad) pesa más que todo lo demás.
- de(equipo, en_cancha): el elegido si sigue en el club (y en la cancha); si no, el de más liderazgo.
- nombrar(estado, j): le da la cinta a otro en tu club. La primera vez es gratis; después alguien se enoja.
- revisar(estado): lo llama el hub; pone capitán al que no tiene y avisa si el tuyo se fue.
- partido(estado, ...): cuenta el partido con la cinta; con los suficientes, el que no era líder se hace.

datos_carrera['capitania'] = {'partidos': {str(id): n}, 'trofeos': {str(id): n}, 'formados': n} (lo leen los logros), y además
'club', 'actual' {'id', 'nombre'}, 'interino' (lo puso el juego, no tú), 'cambio' (fecha del último cambio) y
'camino' {str(id): [partidos, suma de notas]} del que se está formando.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any, Optional

logger = logging.getLogger(__name__)

BONO = 1.02                      # lo que rinden de más los compañeros de un capitán líder
PARTIDOS_FORMARSE, NOTA_FORMARSE = 15, 6.5
DIAS_ENTRE_CAMBIOS = 45          # cambiar antes que esto le cae mal a todo el plantel
EDAD_VETERANO = 30
CONVENCE = 80                    # un líder con este liderazgo convence figuras y calma al plantel en las malas
MANDA, FLOJO = 60, 40            # desde aquí el plantel aplaude al nuevo; por debajo de FLOJO, murmura
MORAL_NUEVO, MORAL_PIERDE, MORAL_PIERDE_PESADO = 4, -4, -8
MORAL_PLANTEL, MORAL_PLANTEL_FLOJO, MORAL_PRONTO, MORAL_SE_VA = 1, -2, -3, -4


# ════════════════════════════════════════════════════════════ quién manda
def es_lider(j: Any) -> bool:
    return 'lider' in (getattr(j, 'rasgo', None), getattr(j, 'personalidad', ''))


def liderazgo(j: Any) -> int:
    """De 0 a 100: cuánto le hace caso el vestuario."""
    edad = int(getattr(j, 'edad', 25) or 25)
    v = 5 + (45 if es_lider(j) else 0)
    v += max(0, min(22, (edad - 18) * 1.7))
    v += max(0, min(18, (int(getattr(j, 'mental', 50) or 50) - 45) * .4))
    v += min(10, int(getattr(j, 'partidos_jugados', 0) or 0) * .4)
    v += {'profesional': 6, 'polemico': -22, 'mercenario': -18}.get(getattr(j, 'personalidad', ''), 0)
    v -= 25 if getattr(j, 'pide_salir', False) else 0
    v -= 20 if getattr(j, 'prestamo', None) else 0
    return int(max(0, min(100, round(v))))


def convence(j: Any) -> bool:
    """¿Pesa tanto como para llamar a una figura y convencerla? (voluntad.py)"""
    return es_lider(j) and liderazgo(j) >= CONVENCE


def candidatos(equipo: Any, n: int = 5) -> list:
    """Los `n` con más liderazgo; a igualdad, el mejor."""
    js = list(getattr(equipo, 'jugadores', None) or [])
    return sorted(js, key=lambda j: (-liderazgo(j), -j.overall, j.id))[:n]


def elegido(equipo: Any) -> Any:
    """El que se eligió a mano, si sigue en el club; None si manda el automático."""
    jid = getattr(equipo, 'capitan', 0) or 0
    return next((j for j in equipo.jugadores if j.id == jid), None) if jid else None


def de(equipo: Any, en_cancha: Optional[list] = None) -> Any:
    """Quien lleva la cinta: el elegido si está; si no, el de más liderazgo (de los que están en la cancha, si se pasan)."""
    js = list(getattr(equipo, 'jugadores', None) or []) if en_cancha is None else list(en_cancha)
    if not js:
        return None
    jid = getattr(equipo, 'capitan', 0) or 0
    suyo = next((j for j in js if getattr(j, 'id', None) == jid), None) if jid else None
    return suyo or max(js, key=lambda j: (liderazgo(j), j.overall, -j.id))


def titular(equipo: Any) -> Any:
    """Quien sale con la cinta si se juega ahora mismo."""
    from alpha_football.engine import _once_titular
    return de(equipo, _once_titular(equipo))


# ════════════════════════════════════════════════════════════ en el partido
def del_partido(equipo: Any, once: list) -> Any:
    """El capitán que da el bono todo el partido: el elegido, aunque empiece en el banco, o el que más manda del once."""
    return elegido(equipo) or de(equipo, once)


def factor(ctx: Any, lado: str, j: Any) -> float:
    """Lo que le suma a `j` tener a su capitán líder en la cancha (partido_ctx.EstadoPartido)."""
    cap = ctx.capitanes.get(lado)
    if cap is None or cap is j:
        return 1.0
    llave = ('capitan', lado)               # se vacía sola cuando cambia la cancha
    if llave not in ctx.bonos:
        ctx.bonos[llave] = BONO if es_lider(cap) and any(x is cap for x in ctx.en_cancha[lado]) else 1.0
    return ctx.bonos[llave]


# ════════════════════════════════════════════════════════════ la cuenta de la carrera
def capitania(estado: dict) -> dict:
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    c = dc.get('capitania')
    if not isinstance(c, dict):
        c = dc['capitania'] = {}
    for k in ('partidos', 'trofeos', 'camino'):
        if not isinstance(c.get(k), dict):
            c[k] = {}
    c['formados'] = int(c.get('formados', 0) or 0)
    return c


def _nombre(j: Any) -> str:
    return getattr(j, 'nombre_completo', '') or f"{j.nombre} {j.apellido}"


def _mover(j: Any, puntos: int) -> None:
    j.moral = max(0, min(100, int(j.moral) + puntos))


def _hoy(estado: dict) -> date:
    from alpha_football import dias
    return dias.hoy(estado)


def _pronto(estado: dict) -> bool:
    try:
        return (_hoy(estado) - date.fromisoformat(capitania(estado)['cambio'])).days < DIAS_ENTRE_CAMBIOS
    except (KeyError, TypeError, ValueError):
        return False


def _anotar(estado: dict, j: Any, interino: bool) -> None:
    mi, c = estado['mi_equipo'], capitania(estado)
    mi.capitan = j.id
    c.update(club=mi.nombre, actual={'id': j.id, 'nombre': _nombre(j)}, interino=interino)


def previsto(estado: dict, j: Any) -> dict:
    """Qué movería dar la cinta a `j`: {'viejo', 'nuevo', 'pierde', 'plantel', 'pronto', 'gratis'} (moral de cada uno)."""
    mi, c = estado['mi_equipo'], capitania(estado)
    viejo = elegido(mi)
    if viejo is j:
        return {'viejo': viejo, 'nuevo': 0, 'pierde': 0, 'plantel': 0, 'pronto': False, 'gratis': True}
    gratis = viejo is None or bool(c.get('interino'))
    pronto = not gratis and _pronto(estado)
    manda = liderazgo(j)
    plantel = MORAL_PLANTEL_FLOJO if manda < FLOJO else 0
    if not gratis and manda >= MANDA and manda > liderazgo(viejo):
        plantel = MORAL_PLANTEL
    pesado = viejo is not None and (es_lider(viejo) or viejo.edad >= EDAD_VETERANO)
    return {'viejo': viejo, 'nuevo': 0 if pronto else MORAL_NUEVO, 'gratis': gratis, 'pronto': pronto,
            'pierde': 0 if gratis else MORAL_PIERDE_PESADO if pesado else MORAL_PIERDE,
            'plantel': plantel if not pronto else min(0, plantel) + MORAL_PRONTO}


def nombrar(estado: dict, j: Any, avisar: bool = True) -> dict:
    """`j` es el nuevo capitán de tu club. Mueve la moral y publica la noticia (`avisar`). Devuelve lo de `previsto`,
    con 'texto' para la pantalla."""
    mi = estado['mi_equipo']
    if not any(x is j for x in mi.jugadores):
        return {}
    if capitania(estado).get('actual') and elegido(mi) is None:      # el anterior acaba de irse: primero, lo que duele
        revisar(estado)
    r, c = previsto(estado, j), capitania(estado)
    viejo = r['viejo']
    if viejo is j:
        _anotar(estado, j, False)
        return dict(r, texto=f"{j.apellido[:1].upper()}{j.apellido[1:]} sigue con la cinta. Confirmado.")
    for x in mi.jugadores:
        _mover(x, r['nuevo'] if x is j else r['pierde'] if x is viejo else r['plantel'])
    _anotar(estado, j, False)
    if not r['gratis']:
        c['cambio'] = _hoy(estado).isoformat()
    if avisar:
        _noticia(estado, j, r)
    return dict(r, texto=f"{j.apellido[:1].upper()}{j.apellido[1:]} es el nuevo capitán." + (" Y van… El plantel ya perdió la cuenta." if r['pronto'] else ""))


def _noticia(estado: dict, j: Any, r: dict) -> None:
    try:
        from alpha_football import noticias as N
        club, viejo = estado['mi_equipo'].nombre, r['viejo']
        cuerpo = f"El técnico de {club} le puso la cinta a {_nombre(j)}. "
        if r['pronto']:
            cuerpo += "Es el segundo cambio en pocas semanas: en el vestuario piden que la próxima vez la cinta venga con velcro. "
        elif liderazgo(j) >= MANDA:
            cuerpo += "El plantel aplaudió. Hasta el utilero, que nunca opina, dijo que sí con la cabeza. "
        elif liderazgo(j) < FLOJO:
            cuerpo += "En el vestuario hubo un silencio largo y una pregunta: «¿Y este quién es?». "
        else:
            cuerpo += "Nadie protestó, que en este vestuario ya es bastante. "
        if viejo is not None and not r['gratis']:
            cuerpo += f"{_nombre(viejo)} la entregó doblada, planchada y sin mirar a nadie."
        N.publicar(estado, 'otro', N.titular(f"{_nombre(j)}, nuevo capitán de {club}", f"{j.apellido}, nuevo capitán"), cuerpo,
                   importancia=3, equipos=[estado['mi_equipo']], jugadores=[x for x in (j, viejo) if x is not None])
    except Exception as e:
        logger.error(f"capitán: no se pudo publicar el cambio: {e}", exc_info=True)


# ════════════════════════════════════════════════════════════ cuando falta
def revisar(estado: dict) -> None:
    """Deja siempre un capitán puesto en tu club. Llega un correo si lo eligió el juego y otro si el tuyo se fue."""
    mi = estado.get('mi_equipo')
    if mi is None or not getattr(mi, 'jugadores', None):
        return
    c = capitania(estado)
    actual = c.get('actual') if c.get('club') == mi.nombre else None
    if not isinstance(actual, dict) or not actual.get('nombre'):
        actual = None
    j = elegido(mi)
    if actual is None:                       # club nuevo para la cuenta: los números de camiseta de allá no valen aquí
        c['partidos'], c['camino'] = {}, {}
        c.pop('cambio', None)
        if j is not None:                    # volviste y el tuyo sigue
            return _anotar(estado, j, False)
    if actual and j is not None and j.id == actual.get('id') and _nombre(j) == actual.get('nombre'):
        return
    if actual:
        mismo = next((x for x in mi.jugadores if _nombre(x) == actual['nombre']), None)
        if mismo is not None:                                   # le cambió el id, no el club
            return _anotar(estado, mismo, bool(c.get('interino')))
        motivo = _por_que(estado, actual['nombre'])
        if not motivo and j is not None and not _recien_llegado(estado, j):      # mismo id y sin salida: se le cambió el nombre
            return _anotar(estado, j, bool(c.get('interino')))
        c['camino'].pop(str(actual.get('id')), None)
        c['partidos'].pop(str(actual.get('id')), None)
    else:
        motivo = 'estreno'
    nuevo = candidatos(mi, 1)[0]
    _anotar(estado, nuevo, True)
    if motivo in ('venta', 'cesion'):
        for x in mi.jugadores:
            _mover(x, MORAL_SE_VA)
        from alpha_football import crecimiento
        crecimiento.mover(estado, 'hinchada', -3 if motivo == 'venta' else -1, "Se fue el capitán")
    _correo(estado, nuevo, motivo, (actual or {}).get('nombre', ''))


def _recien_llegado(estado: dict, j: Any) -> bool:
    mi = estado['mi_equipo'].nombre
    return any(p.get('jugador') == _nombre(j) and p.get('a') == mi and _de_ahora(estado, p)
               for p in (estado.get('datos_carrera') or {}).get('historial_pases') or [])


def _de_ahora(estado: dict, pase: dict) -> bool:
    """De esta temporada o la pasada: un pase más viejo es otra historia."""
    t = int(estado.get('temporada', 1) or 1)
    return t - int(pase.get('temporada', t) or t) <= 1


def _por_que(estado: dict, nombre: str) -> str:
    """'venta', 'cesion', 'libre' o 'retiro': cómo se fue el que llevaba la cinta. Vacío si no consta."""
    from alpha_football import prestamos
    mi = estado['mi_equipo'].nombre
    if any(_nombre(x) == nombre for x in (f[0] if isinstance(f, (tuple, list)) else f for f in prestamos.cedidos(estado, mi))):
        return 'cesion'
    if any(r.get('nombre') == nombre for r in estado.get('retiros_ultimos') or []):
        return 'retiro'
    pase = next((p for p in reversed((estado.get('datos_carrera') or {}).get('historial_pases') or [])
                 if p.get('jugador') == nombre and p.get('de') == mi and _de_ahora(estado, p)), None)
    return '' if pase is None else 'libre' if str(pase.get('a', '')).startswith('Libre') else 'venta'


def _correo(estado: dict, j: Any, motivo: str, antes: str) -> None:
    try:
        from alpha_football import correo as C
        asunto, cuerpo = {
            'estreno': (f"Falta capitán: por ahora, {j.nombre_corto}",
                        f"Míster, la cinta andaba en el fondo de una maleta. Se la puse a {C.negrita(_nombre(j))} por ser el que más "
                        f"manda del vestuario (liderazgo {liderazgo(j)}). Confírmelo o elija a otro: esta primera vez nadie se enoja."),
            'venta': (f"Se fue {antes} con la cinta puesta",
                      f"{C.negrita(antes)} se fue y el plantel lo sintió: la moral bajó. Mientras usted decide, la lleva "
                      f"{C.negrita(_nombre(j))} (liderazgo {liderazgo(j)}). Elija al nuevo capitán."),
            'cesion': (f"Cedimos al capitán: {antes}",
                       f"Prestar al capitán es como prestar las llaves de la casa: la moral del plantel bajó. Mientras usted decide, la "
                       f"lleva {C.negrita(_nombre(j))} (liderazgo {liderazgo(j)}). Elija al nuevo capitán."),
            'retiro': (f"{antes} se retira y deja la cinta",
                       f"{C.negrita(antes)} colgó los botines y dejó la cinta en la percha. La toma {C.negrita(_nombre(j))} "
                       f"(liderazgo {liderazgo(j)}). Si prefiere a otro, está a tiempo."),
        }.get(motivo) or (f"{antes} ya no está: la cinta pasa a {j.nombre_corto}",
                          f"{C.negrita(antes)} dejó el club y la cinta no se manda por correo. La toma {C.negrita(_nombre(j))} "
                          f"(liderazgo {liderazgo(j)}). Si prefiere a otro, está a tiempo.")
        C.enviar(estado, 'club', asunto, cuerpo, C.accion('team_screen', "ELEGIR CAPITÁN", ventana='capitan'), jugador=j)
    except Exception as e:
        logger.error(f"capitán: no se pudo avisar ({motivo}): {e}", exc_info=True)


# ════════════════════════════════════════════════════════════ después del partido y con la copa
def partido(estado: dict, equipo: Any, reporte: list, jugaron: set) -> None:
    """Tras cada partido oficial tuyo: cuenta para quien llevó la cinta y, si no era líder, lo acerca a serlo."""
    try:
        j = de(equipo, [x for x in equipo.jugadores if x.id in jugaron])
        if j is None:
            return
        c, k = capitania(estado), str(j.id)
        c['partidos'][k] = int(c['partidos'].get(k, 0) or 0) + 1
        if es_lider(j):
            return
        n, suma = c['camino'].get(k) or (0, 0.0)
        nota = next((float(r.get('nota') or 6.0) for r in reporte or [] if r.get('id') == j.id), 6.0)
        c['camino'][k] = [n + 1, round(suma + nota, 1)]
        if n + 1 >= PARTIDOS_FORMARSE and (suma + nota) / (n + 1) >= NOTA_FORMARSE:
            _se_hace_lider(estado, c, j)
    except Exception as e:
        logger.error(f"capitán: no se pudo contar el partido: {e}", exc_info=True)


def _se_hace_lider(estado: dict, c: dict, j: Any) -> None:
    if not getattr(j, 'rasgo', None):
        j.rasgo = 'lider'
    elif j.personalidad not in ('polemico', 'mercenario'):
        j.personalidad = 'lider'
    else:
        return
    c['camino'].pop(str(j.id), None)
    c['formados'] += 1
    from alpha_football import crecimiento
    crecimiento.mover(estado, 'hinchada', 1.5, "El capitán se hizo líder")
    from alpha_football import correo as C, noticias as N
    nombre, club = _nombre(j), estado['mi_equipo'].nombre
    C.enviar(estado, 'club', f"{j.nombre_corto} ya es un líder",
             f"{PARTIDOS_FORMARSE} partidos con la cinta y {C.negrita(nombre)} cambió: ahora habla él y se callan todos, incluido el "
             "del parlante. Desde hoy es líder y con él en la cancha los compañeros rinden un poco más.",
             C.accion('plantilla_screen', "VER PLANTILLA"), jugador=j)
    N.publicar(estado, 'otro', N.titular(f"{nombre} se hizo líder con la cinta de {club}", f"{j.apellido} se hizo líder con la cinta"),
               f"Empezó pidiendo permiso para pedir la palabra y hoy {nombre} da la charla él solo. En {club} dicen que la cinta le quedaba "
               "grande y que creció él.", importancia=3, equipos=[estado['mi_equipo']], jugadores=[j])


def frase_copa(estado: dict, club: Any) -> str:
    """Para la noticia de una copa tuya: quién la levantó. Vacía si la ganó otro."""
    mi = estado.get('mi_equipo')
    if mi is None or getattr(club, 'nombre', club) != mi.nombre or not mi.jugadores:
        return ''
    return f" El primero en levantarla fue el capitán, {_nombre(de(mi))}. El resto hizo fila."


def levanto(estado: dict, j: Any) -> None:
    """`j` levantó una copa con la cinta puesta."""
    if j is not None:
        t = capitania(estado)['trofeos']
        t[str(j.id)] = int(t.get(str(j.id), 0) or 0) + 1
