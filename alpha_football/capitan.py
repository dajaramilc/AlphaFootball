# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL CAPITÁN
Quién lleva la cinta, qué da y qué pasa cuando cambia de brazo. Sin UI.

- natural(j): el nivel con que llega cada quien (data/lideres.py, revisado uno por uno, o el que ponga el editor); None si no consta.
- liderazgo(j): de 0 a 100. Ser líder (rasgo o personalidad) pesa más que todo lo demás.
- de(equipo, en_cancha): el elegido si sigue en el club (y en la cancha); si no, el de más liderazgo.
- nombrar(estado, j): le da la cinta a otro en tu club. La primera vez es gratis; después alguien se enoja.
- revisar(estado): lo llama el hub; pone capitán al que no tiene y avisa si el tuyo se fue.
- rango(j): 0 no es líder, 1 a 4, 5 = ALPHA. Cuánto da depende del rango; si queda corto para el tamaño del club, el plantel se desanima.
- partido(estado, ...): cuenta el partido con la cinta; con los suficientes, el que no era líder se hace.

datos_carrera['capitania'] = {'partidos': {str(id): n}, 'trofeos': {str(id): n}, 'formados': n} (lo leen los logros), y además
'club', 'actual' {'id', 'nombre'}, 'interino' (lo puso el juego, no tú), 'cambio' (fecha del último cambio), 'corto' (partidos seguidos con la cinta grande) y
'camino' {str(id): [partidos, suma de notas]} del que se está formando.
"""
from __future__ import annotations

import logging
from datetime import date
from functools import lru_cache
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Los rangos de líder: 0 = no es líder, 1 a 4, y 5 = ALPHA. Salen del liderazgo; el ALPHA además se gana.
ALPHA = 5
RANGO = {0: "Callado", 1: "Con voz", 2: "Referente", 3: "Capitán", 4: "Mariscal", ALPHA: "Líder ALPHA"}
CORTES = ((85, 4), (76, 3), (66, 2))                   # liderazgo desde el que se llega a cada uno
ANCLA = {1: 58, 2: 68, 3: 78, 4: 88, ALPHA: 95}        # el liderazgo con que llega cada nivel natural; la cinta le suma encima
ALPHA_LIDERAZGO, ALPHA_MEDIA, ALPHA_CINTA = 88, 88, 40  # mucho mando y, además, ser una estrella o llevar años con la cinta
CINTA_COPA = 8                                         # levantar una copa vale por ocho partidos con la cinta
BONO = {0: 1.0, 1: 1.005, 2: 1.01, 3: 1.015, 4: 1.02, ALPHA: 1.03}     # lo que rinden de más sus compañeros
GANAR = {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, ALPHA: 3}       # moral de más al ganar con él en la cancha
PERDER = {0: 1.0, 1: .8, 2: .7, 3: .6, 4: .5, ALPHA: .3}               # la parte de la derrota que le llega al plantel
PIDE_EL_CLUB = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}          # escalón del club (crecimiento.py) -> rango que espera el plantel
QUEDA_CORTO = {1: (1, 60), 2: (2, 52), 3: (3, 45), 4: (4, 42)}         # rangos que le faltan -> (moral por partido, hasta dónde baja)
AVISO_PLANTEL, AVISO_PRESIDENTE, AVISO_CADA = 3, 6, 6   # partidos seguidos con la cinta corta
CONFIANZA_CORTO, MORAL_ARREGLO = -3, 3
PARTIDOS_FORMARSE, NOTA_FORMARSE = 15, 6.5
DIAS_ENTRE_CAMBIOS = 45          # cambiar antes que esto le cae mal a todo el plantel
EDAD_VETERANO = 30
CONVENCE = 4                     # desde este rango convence figuras y calma al plantel en las malas
MANDA, FLOJO = 60, 40            # desde aquí el plantel aplaude al nuevo; por debajo de FLOJO, murmura
MORAL_NUEVO, MORAL_PIERDE, MORAL_PIERDE_PESADO = 4, -4, -8
MORAL_PLANTEL, MORAL_PLANTEL_FLOJO, MORAL_PRONTO, MORAL_SE_VA = 1, -2, -3, -4


# ════════════════════════════════════════════════════════════ quién manda
@lru_cache(maxsize=1)
def _tabla() -> dict:
    from alpha_football.data.lideres import NIVELES
    return {k: n for n, nombres in NIVELES.items() for k in nombres.split()}


@lru_cache(maxsize=16384)
def _de_la_tabla(nombre: str, cara: str) -> Optional[int]:
    from alpha_football.aspecto import normal
    t = _tabla()
    return t.get(normal(nombre), t.get(normal(cara)) if cara else None)


def natural(j: Any) -> Optional[int]:
    """El nivel de líder que trae de casa (0 a 5): el del editor o el de la tabla. None: nadie lo ha revisado (cantera, inventados)."""
    fijo = getattr(j, 'lider_fijo', -1)
    if fijo >= 0:
        return fijo
    nombre = getattr(j, 'nombre_completo', '')
    n = _de_la_tabla(nombre, getattr(j, 'cara', '') or '') if nombre else None
    return 1 if n == 0 and _se_lo_gano(j) else n


def _se_lo_gano(j: Any) -> bool:
    """No lo era, pero ya lo es: hizo el curso o se formó con la cinta (partidas de antes de la tabla). Que le haya salido el carácter en un
    sorteo no cuenta."""
    return getattr(j, 'rasgo', None) == 'lider' or (getattr(j, 'personalidad', '') == 'lider' and int(getattr(j, 'cinta', 0) or 0) >= PARTIDOS_FORMARSE)


def aprende(j: Any) -> None:
    """Se hizo líder en la partida: entra por el primer escalón, aunque la tabla o el editor lo tuvieran en cero."""
    if natural(j) == 0:
        j.lider_fijo = 1


def es_lider(j: Any) -> bool:
    n = natural(j)
    if n is not None:
        return n > 0
    return 'lider' in (getattr(j, 'rasgo', None), getattr(j, 'personalidad', ''))


def _con_cinta(j: Any, base: int) -> float:
    return ANCLA[base] + min(12, int(getattr(j, 'cinta', 0) or 0) * .3)


def liderazgo(j: Any) -> int:
    """De 0 a 100: cuánto le hace caso el vestuario."""
    base = natural(j)
    if base:
        v = _con_cinta(j, base)
        return int(max(0, min(100, round(v - (25 if getattr(j, 'pide_salir', False) else 0) - (20 if getattr(j, 'prestamo', None) else 0)))))
    edad = int(getattr(j, 'edad', 25) or 25)
    v = 5 + (45 if es_lider(j) else 0)
    v += max(0, min(22, (edad - 18) * 1.7))
    v += max(0, min(18, (int(getattr(j, 'mental', 50) or 50) - 45) * .4))
    v += min(12, int(getattr(j, 'cinta', 0) or 0) * .3)
    v += {'profesional': 6, 'polemico': -22, 'mercenario': -18}.get(getattr(j, 'personalidad', ''), 0)
    v -= 25 if getattr(j, 'pide_salir', False) else 0
    v -= 20 if getattr(j, 'prestamo', None) else 0
    return int(max(0, min(100, round(v))))


def convence(j: Any) -> bool:
    """¿Pesa tanto como para llamar a una figura y convencerla? (voluntad.py)"""
    return rango(j) >= CONVENCE


def rango(j: Any) -> int:
    """0 si no es líder; de 1 a 4 según su liderazgo; 5 (ALPHA) si manda mucho y además es una estrella o ya es historia con la cinta."""
    if j is None or not es_lider(j):
        return 0
    base = natural(j)
    if base == ALPHA:
        return ALPHA
    if base:                                 # no se pierde por querer irse ni por bajar de media; a ALPHA solo se llega con la cinta
        return ALPHA if int(getattr(j, 'cinta', 0) or 0) >= ALPHA_CINTA and base >= 3 else next((r for corte, r in CORTES if _con_cinta(j, base) >= corte), 1)
    v = liderazgo(j)
    if v >= ALPHA_LIDERAZGO and (j.overall >= ALPHA_MEDIA or int(getattr(j, 'cinta', 0) or 0) >= ALPHA_CINTA):
        return ALPHA
    return next((r for corte, r in CORTES if v >= corte), 1)


def en_frase(r: int) -> str:
    """El rango dentro de un texto: que «Capitán» no se confunda con llevar la cinta."""
    return RANGO[r] if r == ALPHA else f"líder «{RANGO[r]}»" if r else "no es líder"


def nombre_rango(j: Any) -> str:
    return RANGO[rango(j)]


def pedido(estado: dict) -> int:
    """El rango que tu plantel espera del capitán, por el tamaño del club."""
    from alpha_football import crecimiento
    return PIDE_EL_CLUB[crecimiento.escalon(estado['mi_equipo'])]


def falta(estado: dict, j: Any = None) -> int:
    """Cuántos rangos le faltan a tu capitán (o a `j`) para lo que es el club. 0 = da la talla."""
    j = j or de(estado['mi_equipo'])
    return max(0, pedido(estado) - rango(j)) if j is not None else 0


def hay_mejor(estado: dict, j: Any) -> Any:
    """El del plantel que más rango tiene, si le gana a `j`; None si no hay a quién darle la cinta."""
    mejor = max(estado['mi_equipo'].jugadores, key=lambda x: (rango(x), liderazgo(x)), default=None)
    return mejor if mejor is not None and rango(mejor) > rango(j) else None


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
        ctx.bonos[llave] = BONO[rango(cap)] if any(x is cap for x in ctx.en_cancha[lado]) else 1.0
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
    if not gratis and not falta(estado, j) and manda >= MANDA and manda > liderazgo(viejo):
        plantel = MORAL_PLANTEL
    if viejo is not None and falta(estado, viejo) and not falta(estado, j):
        plantel += MORAL_ARREGLO             # por fin uno a la altura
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
    c['corto'] = 0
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
        elif falta(estado, j):
            cuerpo += f"Hubo aplausos, pero cortos: un club {_que_club(estado)} esperaba a alguien con más mando. "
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
                        f"manda del vestuario ({en_frase(rango(j)) if rango(j) else 'no es líder, pero es lo que hay'}). Confírmelo o elija a otro: esta primera vez nadie se enoja."),
            'venta': (f"Se fue {antes} con la cinta puesta",
                      f"{C.negrita(antes)} se fue y el plantel lo sintió: la moral bajó. Mientras usted decide, la lleva "
                      f"{C.negrita(_nombre(j))} ({en_frase(rango(j)) if rango(j) else 'no es líder, pero es lo que hay'}). Elija al nuevo capitán."),
            'cesion': (f"Cedimos al capitán: {antes}",
                       f"Prestar al capitán es como prestar las llaves de la casa: la moral del plantel bajó. Mientras usted decide, la "
                       f"lleva {C.negrita(_nombre(j))} ({en_frase(rango(j)) if rango(j) else 'no es líder, pero es lo que hay'}). Elija al nuevo capitán."),
            'retiro': (f"{antes} se retira y deja la cinta",
                       f"{C.negrita(antes)} colgó los botines y dejó la cinta en la percha. La toma {C.negrita(_nombre(j))} "
                       f"({en_frase(rango(j)) if rango(j) else 'no es líder, pero es lo que hay'}). Si prefiere a otro, está a tiempo."),
        }.get(motivo) or (f"{antes} ya no está: la cinta pasa a {j.nombre_corto}",
                          f"{C.negrita(antes)} dejó el club y la cinta no se manda por correo. La toma {C.negrita(_nombre(j))} "
                          f"({en_frase(rango(j)) if rango(j) else 'no es líder, pero es lo que hay'}). Si prefiere a otro, está a tiempo.")
        C.enviar(estado, 'club', asunto, cuerpo, C.accion('team_screen', "ELEGIR CAPITÁN", ventana='capitan'), jugador=j)
    except Exception as e:
        logger.error(f"capitán: no se pudo avisar ({motivo}): {e}", exc_info=True)


# ════════════════════════════════════════════════════════════ después del partido y con la copa
def partido(estado: dict, equipo: Any, reporte: list, jugaron: set) -> None:
    """Tras cada partido oficial tuyo: cuenta para quien llevó la cinta y, si no era líder, lo acerca a serlo."""
    try:
        _a_la_altura(estado)
        j = de(equipo, [x for x in equipo.jugadores if x.id in jugaron])
        if j is None:
            return
        c, k = capitania(estado), str(j.id)
        c['partidos'][k] = int(c['partidos'].get(k, 0) or 0) + 1
        _suma_cinta(estado, j, 1)
        if es_lider(j):
            return
        n, suma = c['camino'].get(k) or (0, 0.0)
        nota = next((float(r.get('nota') or 6.0) for r in reporte or [] if r.get('id') == j.id), 6.0)
        c['camino'][k] = [n + 1, round(suma + nota, 1)]
        if n + 1 >= PARTIDOS_FORMARSE and (suma + nota) / (n + 1) >= NOTA_FORMARSE:
            _se_hace_lider(estado, c, j)
    except Exception as e:
        logger.error(f"capitán: no se pudo contar el partido: {e}", exc_info=True)


def _suma_cinta(estado: dict, j: Any, cuanto: int) -> None:
    """Partidos y copas con la cinta puesta: el líder que ya lo era sube de rango."""
    antes = rango(j)
    j.cinta = int(getattr(j, 'cinta', 0) or 0) + cuanto
    ahora = rango(j)
    if ahora <= antes or not antes:
        return
    from alpha_football import correo as C, noticias as N
    nombre, club = _nombre(j), estado['mi_equipo'].nombre
    if ahora == ALPHA:
        C.enviar(estado, 'club', f"{j.nombre_corto} es Líder ALPHA",
                 f"No hay rango más alto. {C.negrita(nombre)} entra al vestuario y se callan hasta los secadores de pelo. Con él en la "
                 f"cancha sus compañeros rinden un {porciento(ALPHA)} más, ganar anima el triple y las derrotas casi no pasan de la puerta.",
                 C.accion('plantilla_screen', "VER PLANTILLA"), jugador=j)
        N.publicar(estado, 'otro', N.titular(f"{nombre} ya es Líder ALPHA de {club}", f"{j.apellido} ya es Líder ALPHA"),
                   f"En {club} ya nadie pregunta quién manda. {nombre} se ganó el rango más alto que da una cinta y, según el utilero, "
                   "también la única silla con cojín.", importancia=4, equipos=[estado['mi_equipo']], jugadores=[j])
    else:
        C.enviar(estado, 'club', f"{j.nombre_corto} sube a {RANGO[ahora]}",
                 f"La cinta le está sentando bien a {C.negrita(nombre)}: pasó de «{RANGO[antes]}» a «{RANGO[ahora]}». El plantel le hace más "
                 "caso y se nota en la cancha y en el ánimo.", C.accion('plantilla_screen', "VER PLANTILLA"), jugador=j)


def porciento(r: int) -> str:
    return f"{(BONO[r] - 1) * 100:.1f}".replace('.0', '').replace('.', ',') + " %"


# ════════════════════════════════════════════════════════════ cuando la cinta le queda grande
def _a_la_altura(estado: dict) -> None:
    """Cada partido con un capitán por debajo de lo que es el club baja la moral, y el plantel, el presidente y la prensa lo dicen.
    Si en el plantel no hay nadie mejor, el golpe es la mitad: ahí el problema es de fichajes, no de elección."""
    mi, c = estado['mi_equipo'], capitania(estado)
    cap = de(mi)
    f = falta(estado, cap)
    if cap is None or not f:
        c['corto'] = 0
        return
    n = c['corto'] = int(c.get('corto', 0) or 0) + 1
    mejor = hay_mejor(estado, cap)
    puntos, piso = QUEDA_CORTO[f]
    if mejor is None:
        puntos = (puntos + 1) // 2 if n % 2 == 0 else 0
    for j in mi.jugadores:
        antes = int(j.moral)
        if j is cap or antes <= piso:
            continue
        j.moral = max(piso, antes - puntos)
        if getattr(j, 'causas_moral', None):
            j.causas_moral[-1]['equipo'] = int(j.causas_moral[-1].get('equipo', 0) or 0) + j.moral - antes
    if n == AVISO_PLANTEL or n > AVISO_PRESIDENTE and (n - AVISO_PLANTEL) % (2 * AVISO_CADA) == 0:
        _reclama_plantel(estado, cap, mejor)
    elif n >= AVISO_PRESIDENTE and (n - AVISO_PRESIDENTE) % (2 * AVISO_CADA) == 0:
        _reclama_presidente(estado, cap, mejor, primera=n == AVISO_PRESIDENTE)


def _que_club(estado: dict) -> str:
    from alpha_football import crecimiento
    nombre = crecimiento.nombre_escalon(crecimiento.escalon(estado['mi_equipo']))
    return nombre[0].lower() + nombre[1:]


def _reclama_plantel(estado: dict, cap: Any, mejor: Any) -> None:
    from alpha_football import correo as C
    mi, nombre = estado['mi_equipo'], C.negrita(_nombre(cap))
    habla = mejor or max((x for x in mi.jugadores if x is not cap), key=lambda x: (liderazgo(x), x.overall), default=None)
    if habla is None:
        return
    if rango(cap):
        que = (f"{nombre} se esfuerza, pero es {en_frase(rango(cap))} y este club pide al menos un {en_frase(pedido(estado))}. Cuando el partido "
               "se pone feo, lo miramos y él nos mira a nosotros.")
    else:
        que = (f"{nombre} lleva la cinta y nadie le hace caso. Ayer pidió silencio y le subieron a la música. En un club {_que_club(estado)} "
               "eso pesa.")
    cierre = ("No lo digo por mí. Bueno, un poco sí." if mejor is not None else
              "El problema es que ninguno de nosotros da la talla. Traiga a alguien que mande, míster.")
    otra = capitania(estado)['corto'] > AVISO_PLANTEL
    C.enviar(estado, 'jugador', "Seguimos igual con la cinta" if otra else "La cinta le queda grande",
             f"Míster, {'otra vez yo' if otra else 'hablo por el vestuario'}. {que} El ánimo está bajando. {cierre}",
             C.accion('team_screen', "ELEGIR CAPITÁN", ventana='capitan'), jugador=habla)


def _reclama_presidente(estado: dict, cap: Any, mejor: Any, primera: bool) -> None:
    from alpha_football import correo as C, directiva as D, noticias as N
    mi, dc = estado['mi_equipo'], estado['datos_carrera']
    dc['confianza'] = max(0, min(100, D.confianza(estado) + CONFIANZA_CORTO))
    salida = (f"En el plantel está {C.negrita(_nombre(mejor))}, que es {en_frase(rango(mejor))}. Yo solo digo." if mejor is not None else
              f"Si no hay a quién dársela, busque en el mercado un {en_frase(pedido(estado))}. O forme uno, pero rápido: no quiero verlo por televisión desde el asilo.")
    C.enviar(estado, 'presidente', "Tenemos que hablar de la cinta" if primera else "Otra vez la cinta, míster",
             f"Míster, esto es un club {_que_club(estado)} y {C.negrita(_nombre(cap))} es {en_frase(rango(cap)) if rango(cap) else 'cualquier cosa menos un líder'}. "
             f"El plantel está desanimado y en el palco ya lo comentan: la directiva confía un poco menos en usted. {salida}",
             C.accion('team_screen', "ELEGIR CAPITÁN", ventana='capitan'), jugador=cap)
    if primera:
        N.publicar(estado, 'crisis', N.titular(f"En {mi.nombre} nadie le hace caso al capitán", f"{mi.corto}: nadie sigue al capitán"),
                   f"{_nombre(cap)} habla y el vestuario mira el celular. Para un club {_que_club(estado)}, dicen adentro, la cinta pide otra voz.",
                   importancia=3, equipos=[mi], jugadores=[cap])


def _se_hace_lider(estado: dict, c: dict, j: Any) -> None:
    antes = natural(j)
    if not getattr(j, 'rasgo', None):
        j.rasgo = 'lider'
    elif j.personalidad not in ('polemico', 'mercenario'):
        j.personalidad = 'lider'
    else:
        return
    if antes == 0:
        j.lider_fijo = 1
    c['camino'].pop(str(j.id), None)
    c['formados'] += 1
    from alpha_football import crecimiento
    crecimiento.mover(estado, 'hinchada', 1.5, "El capitán se hizo líder")
    from alpha_football import correo as C, noticias as N
    nombre, club = _nombre(j), estado['mi_equipo'].nombre
    C.enviar(estado, 'club', f"{j.nombre_corto} ya es un líder",
             f"{PARTIDOS_FORMARSE} partidos con la cinta y {C.negrita(nombre)} cambió: ahora habla él y se callan todos, incluido el "
             f"del parlante. Desde hoy es {en_frase(rango(j))} y con él en la cancha los compañeros rinden un poco más.",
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
        _suma_cinta(estado, j, CINTA_COPA)
