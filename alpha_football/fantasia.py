# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — JUGADAS DE FANTASÍA
Quién se anima a un lujo, si le sale y qué cambia. La usan el motor (engine.py), el estado del partido (partido_ctx.py) y el
cierre del partido del usuario. Los dibujos viven en ui/jugadas_vivas.py y ui/gol_animado.py con estas mismas claves.

- gusto(j): con qué frecuencia lo intenta. Manda la técnica; la fama y el carácter empujan.
- acierto(j, truco): con qué probabilidad le sale.
- intenta(ctx, j, ja, portero): el lujo de esta jugada o None.
- Si sale, deja atrás a su marca (BONO), gana nota y moral, y a veces el rival le responde con una patada.
- Si falla, pierde la pelota y el rival sale a la contra unos minutos.
- Jugador.lujos: los que le salieron en la temporada; suman fama y cariño (estatus.py).
- tras_partido(estado, ...): la noticia del partido del usuario y lo que recuerda la prensa.
"""
from __future__ import annotations

import logging
import random
from typing import Any, Optional

logger = logging.getLogger(__name__)

BONO = 1.065                    # lo que rinde su ataque cuando deja atrás a la marca
CONTRA = (1.04, 2)              # el rival tras robársela: (ataque, minutos)
TOPE_MORAL = 3                  # lo que puede subir o bajar la moral por lujos en un partido
PROB_PATADA = 0.025             # que el burlado le entre fuerte
FAMA_LUJO, TOPE_FAMA = 0.04, 4.0
CARINO_LUJO, TOPE_CARINO = 0.06, 6.0
MUCHOS = 4                      # lujos en un partido que ya son noticia
GOLAZO = 0.10                   # un gol de lujo es noticia desde esta dificultad

_CARACTER = {'polemico': 1.35, 'profesional': 0.75, 'mercenario': 1.1}
_PUESTO = {'DEL': 1.0, 'MED': 0.9, 'DEF': 0.3, 'POR': 0.0}


def _t(clave, nombre, dif, clases, *frases, pase=False, remate=False, pierna=None):
    return {'clave': clave, 'nombre': nombre, 'dif': dif, 'clases': clases, 'frases': frases, 'pase': pase, 'remate': remate,
            'arranque': pierna or clave}


# {j} encara o remata, {a} da el pase. `dif`: lo difícil que es. `clases`: con qué puede terminar si es gol (gol_animado).
TRUCOS = [
    _t('elastica', "la elástica", .06, ('cruzado', 'angulo'), "{j} le hace la elástica a su marca y encara...", "¡Qué elástica de {j}! Lo deja mirando para otro lado..."),
    _t('croqueta', "la croqueta", .02, ('cruzado', 'rincon'), "{j} sale con una croqueta entre dos...", "Croqueta de {j}, de un pie al otro, y pasa..."),
    _t('arcoiris', "el arcoíris", .20, ('angulo', 'vaselina'), "{j} levanta la pelota en arcoíris por encima del defensa...", "¡Un arcoíris de {j}! La tribuna se para..."),
    _t('foca', "las cabecitas", .22, ('angulo', 'cruzado'), "{j} se la lleva a puras cabecitas y nadie sabe cómo quitársela...", "{j} corre dando cabecitas, como una foca..."),
    _t('cola_vaca', "la cola de vaca", .05, ('cruzado', 'rincon'), "{j} engancha con una cola de vaca y el defensa pasa de largo...", "Cola de vaca de {j} al borde del área..."),
    _t('freno', "el freno", .00, ('rincon', 'cruzado'), "{j} frena en seco, el defensa sigue derecho y queda solo...", "{j} corre, frena en seco y arranca otra vez..."),
    _t('doble_cano', "los dos caños", .16, ('cruzado', 'regate'), "{j} tira dos caños seguidos y entra al área...", "¡Dos caños de {j}! Uno a cada defensa..."),
    _t('espuela', "la espuela", .10, ('cruzado', 'rincon'), "{j} se la pasa a sí mismo de espuela y se va...", "Autopase de espuela de {j}, que deja clavado a su marca..."),
    _t('suela', "la suela", .00, ('rincon', 'angulo'), "{j} la esconde con la suela y sale por el otro lado...", "{j} la arrastra con la suela, amaga y se va..."),
    _t('cano', "el caño", .02, ('cruzado',), "{j} le hace un caño al defensa y encara..."),
    _t('sombrero', "el sombrero", .08, ('cruzado', 'volea'), "{j} le hace un sombrero al defensa y remata..."),
    _t('bicicleta', "la bicicleta", .00, ('angulo',), "{j} amaga con una bicicleta y sale disparado..."),
    _t('ruleta', "la ruleta", .04, ('rincon',), "{j} pisa la pelota, gira en ruleta y sale..."),
    _t('rabona_pase', "el centro de rabona", .12, ('cabezazo', 'volea', 'palomita'), "{a} centra de rabona y {j} ataca la pelota...", "¡Centro de rabona de {a}! {j} llega a buscarla...", pase=True),
    _t('trivela_pase', "el pase de tres dedos", .06, ('contragolpe', 'cruzado'), "{a} la mete de tres dedos y {j} se escapa...", "Pase de tres dedos de {a} que dobla la esquina: {j} encara...", pase=True),
    _t('sin_mirar', "el pase sin mirar", .05, ('remate', 'rincon'), "{a} se la da sin mirar y {j} queda de frente al arco...", "{a} mira a un lado, la suelta al otro sin mirar y {j} la recibe solo...", pase=True),
    _t('de_espalda', "el pase de espalda", .18, ('volea', 'remate'), "{a} la baja de espalda y se la deja a {j}...", "¡Pase de espalda de {a}! {j} la empalma...", pase=True),
    _t('tacos', "la pared de taco", .08, ('remate', 'rincon'), "{j} y {a} arman una pared de taco en la frontal...", "Pared de taco: {a} se la devuelve a {j} y la defensa no la ve...", pase=True),
    _t('cuchara', "el pase de cuchara", .07, ('vaselina', 'volea'), "{a} la pica de cuchara por encima de todos y {j} aparece...", "Pase de cuchara de {a} y {j} se mete a la espalda de la defensa...", pase=True),
    _t('escorpion', "el escorpión", .30, ('escorpion',), "{a} la cuelga pasada y {j} se tira a lo escorpión...", pase=True, remate=True, pierna='desborde'),
    _t('chilena', "la chilena", .18, ('chilena',), "{a} la levanta y {j} se acomoda para la chilena...", "{a} la cuelga desde la banda y {j} vuela de chilena...", pase=True, remate=True, pierna='desborde'),
    _t('tijera', "la tijera", .15, ('tijera',), "{a} centra a media altura y {j} se acuesta en el aire para la tijera...", pase=True, remate=True, pierna='desborde'),
    _t('taconazo', "el taconazo", .12, ('taconazo',), "{a} la manda al primer palo y {j} la busca con el tacón...", pase=True, remate=True, pierna='desborde'),
    _t('rabona', "la rabona", .14, ('rabona',), "{j} se perfila mal, cruza la pierna y prueba de rabona...", remate=True, pierna='zapatazo'),
    _t('trivela', "el tiro con tres dedos", .05, ('trivela',), "{j} la acomoda y le pega con la cara de afuera, tres dedos...", remate=True, pierna='zapatazo'),
]
POR_CLAVE = {t['clave']: t for t in TRUCOS}

_ROBADA = ("{d} le roba la fantasía y sale jugando.", "{d} no se come el lujo: le roba la fantasía.", "{d} espera, no compra, y le roba la fantasía.")
_PIFIA = ("{j} le pega al aire y la pelota sigue de largo.", "{j} tropieza con la pelota y el rival agradece.")
PATADA = ("{j} no se aguanta el lujo de {a} y le entra fuerte: amarilla.", "A {j} no le gustó {t} de {a}: patada y amarilla.",
          "{j} va a cobrarle {t} a {a}. Amarilla.")


def gusto(j: Any) -> float:
    """Con qué frecuencia intenta un lujo cuando la jugada pasa por él (0 a 0.45)."""
    tec = float(getattr(j, 'tecnica', 60) or 60)
    base = 0.05 + max(0.0, tec - 62) * 0.0085
    try:
        from alpha_football.estatus import renombre
        base += max(0.0, renombre(j) - 50) * 0.0015
    except Exception as e:
        logger.debug(f"fantasia: sin fama para {getattr(j, 'apellido', '?')}: {e}")
    base *= _PUESTO.get(getattr(j, 'posicion', 'MED'), 0.8) * _CARACTER.get(getattr(j, 'personalidad', ''), 1.0)
    moral = float(getattr(j, 'moral', 70) or 70)
    return max(0.0, min(0.45, base * (0.7 if moral < 40 else 1.15 if moral >= 85 else 1.0)))


def acierto(j: Any, truco: dict) -> float:
    return max(0.15, min(0.88, 0.61 + (float(getattr(j, 'tecnica', 60) or 60) - 75) * 0.014 - truco['dif']))


def intenta(ctx: Any, j: Any, ja: list, portero: Any = None) -> Optional[dict]:
    """El lujo que se intenta en esta jugada: {'t': truco, 'sale': bool, 'autor', 'pasador'} o None. El autor es quien lo hace
    (en un pase de lujo, el que la da)."""
    if ctx is None or getattr(j, 'posicion', '') == 'POR':
        return None
    llave = ('lujo', ctx_clave(j))
    p = ctx.bonos.get(llave)
    if p is None:
        p = ctx.bonos[llave] = gusto(j)
    if random.random() >= p:
        return None
    libres = [x for x in ja if x is not j and getattr(x, 'posicion', '') in ('MED', 'DEL')]
    usados = ctx.lujos_vistos
    posibles = [t for t in TRUCOS if t['clave'] not in usados and (libres or not t['pase'])]
    if not posibles:
        usados.clear()
        posibles = [t for t in TRUCOS if libres or not t['pase']]
    tec = float(getattr(j, 'tecnica', 60) or 60)
    t = random.choices(posibles, weights=[(0.5 if x['remate'] else 1.0) * max(0.15, 1.0 - x['dif'] * (3.2 if tec < 80 else 1.6)) for x in posibles])[0]
    usados.add(t['clave'])
    pasador = random.choices(libres, weights=[max(1.0, float(getattr(x, 'tecnica', 60) or 60) - 50) for x in libres])[0] if t['pase'] else None
    autor = pasador if t['pase'] and not t['remate'] else j
    return {'t': t, 'sale': random.random() < acierto(autor, t), 'autor': autor, 'pasador': pasador}


def ctx_clave(j: Any):
    from alpha_football.partido_ctx import clave
    return clave(j)


def frase(lujo: dict, j: Any) -> str:
    return random.choice(lujo['t']['frases']).format(j=j.nombre_completo, a=getattr(lujo['pasador'], 'nombre_completo', ''))


def fallo(lujo: dict, j: Any, defensor: Any) -> tuple:
    """(tipo de evento, cómo terminó) de un lujo que no salió."""
    if lujo['t']['remate']:
        return 'tiro', random.choice(_PIFIA).format(j=j.nombre_completo)
    if getattr(defensor, 'posicion', '') == 'POR':
        return 'tiro', _PIFIA[1].format(j=j.nombre_completo)
    return 'defensa', random.choice(_ROBADA).format(d=defensor.nombre_completo)


def marca(lujo: dict) -> dict:
    """Lo que queda escrito en el evento."""
    return {'clave': lujo['t']['clave'], 'nombre': lujo['t']['nombre'], 'sale': lujo['sale'], 'autor': lujo['autor']}


def aplicar(ctx: Any, ev: dict, minuto: int) -> None:
    """Lo que un lujo mueve en el partido. Lo llama partido_ctx.aplicar_evento."""
    lujo = ev['lujo']
    ctx.lujos_vistos.add(lujo['clave'])      # en vivo se simula sobre una copia: lo que ya se vio no se repite
    k = ctx_clave(lujo['autor'])
    lado = ctx.lado_jugador.get(k)
    bien, mal = ctx.lujos.get(k, (0, 0))
    ctx.lujos[k] = (bien + 1, mal) if lujo['sale'] else (bien, mal + 1)
    signo = 1 if lujo['sale'] else -1
    ctx.notas[k] = ctx.notas.get(k, 0.0) + (0.15 if lujo['sale'] else -0.15)
    tope = lambda x: max(-TOPE_MORAL, min(TOPE_MORAL, x))
    cambia = tope(bien - mal + signo) - tope(bien - mal)
    if cambia:
        ctx.moral[k] = ctx.moral.get(k, 0) + cambia
    if not lujo['sale'] and lado in ('l', 'v'):
        ctx.efectos.append(('v' if lado == 'l' else 'l', 'ataque', CONTRA[0], minuto + CONTRA[1]))


def fama(j: Any) -> float:
    return min(TOPE_FAMA, _lujos(j) * FAMA_LUJO)


def carino(j: Any) -> float:
    return min(TOPE_CARINO, _lujos(j) * CARINO_LUJO)


def _lujos(j: Any) -> int:
    try:
        return max(0, int(getattr(j, 'lujos', 0) or 0))
    except (TypeError, ValueError):
        return 0


# ════════════════════════════════════════════════════════════ después del partido
_GOL = (("{n} la mete de lujo: {t} ante {r}", "Golazo de fantasía de {n} ante {r}", "{n} firma {t} y la tribuna se vuelve loca", "El gol del año: {t} de {n}",
         "{n} inventa {t} y termina en gol", "¿Vieron eso? {n} y {t}", "{n} se viste de mago ante {r}", "Póngale marco: {t} de {n}"),
        ("Golazo de lujo de {n}", "{n}, el mago", "{n} la metió de lujo"))
_BAILE = (("{n} bailó a {r}", "{n} hizo lo que quiso con {r}", "Noche de lujos de {n} ante {r}", "{n} juega en el recreo: {c} lujos", "{c} lujos de {n} y {r} mareado",
           "{r} todavía busca a {n}", "{n} repartió magia ante {r}"),
          ("{n} bailó a todos", "Los lujos de {n}", "{n} se divirtió"))
_CARO = (("El lujo le salió caro a {n}", "{n} quiso adornarse y {r} se lo cobró", "Menos lujo, {n}", "A {n} se le fue la mano con la fantasía"),
         ("Menos lujo, {n}", "El lujo de {n} salió caro"))


def resumen(ctx: Any, eventos: list) -> list:
    """[{'j', 'lado', 'bien', 'mal', 'gol': nombre del truco o ''}] de los que se animaron, de más a menos."""
    goles = {}
    for e in eventos or []:
        if (e.get('tipo') == 'gol' and (e.get('lujo') or {}).get('sale') and POR_CLAVE[e['lujo']['clave']]['dif'] >= GOLAZO
                and e['lujo'].get('autor', e.get('jugador')) is e.get('jugador')):      # el lujo del pasador no es del goleador
            goles[ctx_clave(e.get('jugador'))] = e['lujo']['nombre']
    out = [{'j': ctx.jugadores.get(k), 'lado': ctx.lado_jugador.get(k), 'bien': b, 'mal': m, 'gol': goles.get(k, '')}
           for k, (b, m) in ctx.lujos.items()]
    vistos = {ctx_clave(x['j']) for x in out if x['j'] is not None}
    out += [{'j': ctx.jugadores.get(k), 'lado': ctx.lado_jugador.get(k), 'bien': 0, 'mal': 0, 'gol': g} for k, g in goles.items() if k not in vistos]
    return sorted((x for x in out if x['j'] is not None), key=lambda x: (bool(x['gol']), x['bien'], -x['mal']), reverse=True)


def tras_partido(estado: dict, ctx: Any, eventos: list, local: Any, visitante: Any, gl: int, gv: int) -> Optional[dict]:
    """La noticia del lujo del partido del usuario (como mucho una) y lo que la prensa va a recordar:
    estado['lujo_partido'] = {'tema', 'nombre', 'id', 'truco', 'mio', 'veces'}. Va antes de cerrar la jornada: los chats lo leen ahí."""
    try:
        return _tras_partido(estado, ctx, eventos, local, visitante, gl, gv)
    except Exception as e:
        logger.error(f"fantasia: no se pudo cerrar el partido: {e}", exc_info=True)
        return None


def _tras_partido(estado: dict, ctx: Any, eventos: list, local: Any, visitante: Any, gl: int, gv: int) -> Optional[dict]:
    estado.pop('lujo_partido', None)
    mi = estado.get('mi_equipo')
    if ctx is None or mi is None or mi.id not in (local.id, visitante.id) or not getattr(ctx, 'lujos', None):
        return None
    mio = 'l' if local.id == mi.id else 'v'
    gano = (gl > gv) if mio == 'l' else (gv > gl)
    gente = resumen(ctx, eventos)
    caso = (next(((x, 'gol') for x in gente if x['gol']), None) or next(((x, 'baile') for x in gente if x['bien'] >= MUCHOS), None)
            or next(((x, 'caro') for x in gente if x['lado'] == mio and x['mal'] >= 2 and x['mal'] > x['bien'] and not gano), None))
    if caso is None:
        return None
    x, tema = caso
    j, club, rival = x['j'], (local, visitante)[x['lado'] == 'v'], (visitante, local)[x['lado'] == 'v']
    formas = {'gol': _GOL, 'baile': _BAILE, 'caro': _CARO}[tema]
    from alpha_football import noticias, titulares
    titular = titulares.escoger(estado, f"lujo_{tema}", *formas, jugador=j, n=j.nombre_completo, r=rival.nombre, t=x['gol'], c=x['bien'])
    marcador = f"{local.nombre} {gl}-{gv} {visitante.nombre}"
    cuerpo = {
        'gol': f"En {marcador}, {j.nombre_completo} marcó después de un lujo: {x['gol']}. El video ya lo vio todo el mundo y la camiseta se pide más.",
        'baile': f"{j.nombre_completo} sacó {x['bien']} lujos en {marcador}. En {rival.nombre} no les hizo ninguna gracia.",
        'caro': f"{j.nombre_completo} perdió {x['mal']} pelotas por adornarse en {marcador}. En la tribuna le pidieron sencillez.",
    }[tema]
    noticias.publicar(estado, 'goleador' if tema == 'gol' else 'otro', titular, cuerpo, 3 if x['lado'] == mio else 2, equipos=[club], jugadores=[j])
    estado['lujo_partido'] = {'tema': tema, 'nombre': j.nombre_completo, 'id': j.id, 'truco': x['gol'], 'mio': x['lado'] == mio, 'veces': x['bien'] if tema == 'baile' else x['mal']}
    return estado['lujo_partido']
