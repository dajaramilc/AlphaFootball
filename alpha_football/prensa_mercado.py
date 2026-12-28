# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — La rueda de prensa pregunta por tu mercado: quién llegó, quién se fue, a quién rechazaste vender, a quién
estás negociando (si se filtró) y por qué no fichaste.

Todo sale de hechos de la partida: datos_carrera['historial_pases'] (negociacion.registrar_pase) y datos_carrera['tratos'].
Cada asunto se pregunta una sola vez. Lo que contestas mueve la moral de los jugadores nombrados, a la afición, a la
directiva o el sueldo que te pide el que quieres fichar (`exigencia`, que lee voluntad.opinion).
"""
from __future__ import annotations

import datetime
import logging
import random
from typing import Optional

logger = logging.getLogger(__name__)

DIAS_VIGENTE = 45               # un pase deja de ser noticia
DIAS_SIN_FICHAR = 21            # tras cerrar el mercado, cuánto te reclaman no haber fichado
SALTO = 3                       # puntos de media sobre el mejor del puesto para hablar de «salto de calidad»
CERCA = 2                       # hasta aquí por debajo del titular, el nuevo le pelea el puesto
JOVEN, VETERANO = 20, 33
MUCHOS = 5                      # caras nuevas en una ventana
FAMOSO = 80
FILTRA, FILTRA_FAMOSO = .45, .85        # probabilidad de que se sepa que negocias por un jugador
RECUERDA = 80
GUINO = {'elogioso': .93, 'motivador': .96, 'provocador': 1.08, 'agresivo': 1.12, 'ironico': 1.05}   # × el sueldo que te pide

# {n} el jugador, {otro} el compañero o el que se fue, {club} el tuyo, {de}/{a} el otro club, {puesto}, {monto}, {cuantos}
BANCO = {
    'negocia': [
        ("Nos cuentan que {club} negocia por {n}, de {de}. ¿Qué hay de cierto?",
         {'elogioso': "Es un jugadorazo. A cualquier técnico le gustaría tenerlo.", 'diplomatico': "Es jugador de {de} y merece respeto. No hablo de gente de otros clubes.",
          'provocador': "Que se decida rápido. Aquí nadie va a rogarle.", 'evasivo': "No sé de qué me habla. Siguiente."}),
        ("Suena fuerte {n} para {club}. ¿Es el {puesto} que le falta a este equipo?",
         {'elogioso': "Encajaría de maravilla con lo que hacemos.", 'humilde': "Estoy contento con los que tengo. Si llega alguien, será para sumar.",
          'ironico': "¿Suena? Suba el volumen, que yo no lo oigo.", 'evasivo': "Del mercado hablamos cuando haya algo firmado."}),
        ("Una fuente nos asegura que ya hubo ofertas por {n}. ¿Se lo va a traer?",
         {'motivador': "Que sepa que aquí hay un proyecto para ganar cosas.", 'diplomatico': "Hay conversaciones con varios. No voy a dar nombres.",
          'agresivo': "Esa fuente debería buscarse un trabajo. Si no quiere venir, que se quede.", 'evasivo': "Yo entreno. Las ofertas las hace la oficina."}),
    ],
    'renueva': [
        ("Se habla de la renovación de {n}. ¿Se queda en {club}?",
         {'elogioso': "Quiero que se quede. Es de los que hacen mejor al resto.", 'diplomatico': "Hay buena voluntad de las dos partes. Vamos sin prisa.",
          'provocador': "La puerta está abierta para entrar y también para salir.", 'evasivo': "Eso se habla en privado, no aquí."}),
        ("{n} todavía no firma su nuevo contrato. ¿Le preocupa perderlo?",
         {'motivador': "No. Sabe lo que estamos construyendo y quiere ser parte.", 'humilde': "Claro que sí. Es importante y vamos a hacer el esfuerzo.",
          'agresivo': "Aquí juega el que quiere estar. El que no, que lo diga.", 'evasivo': "Cuando haya noticias, se las daremos."}),
    ],
    'rechazo': [
        ("{a} vino por {n} y usted dijo que no. ¿Era intocable?",
         {'elogioso': "Para mí, sí. Jugadores así no se venden.", 'diplomatico': "La oferta no era buena para el club. Nada más.",
          'provocador': "Que {a} se busque el suyo. Este es nuestro.", 'humilde': "Lo pensamos mucho. También entiendo que al jugador le ilusione."}),
        ("Rechazaron la oferta de {a} por {n}. ¿El jugador quería irse?",
         {'motivador': "Quiere ganar aquí. Lo veo en cada entrenamiento.", 'agresivo': "Tiene contrato. Lo que quiera lo hablamos cuando se acabe.",
          'humilde': "Es normal que lo piense. Le toca al club convencerlo de quedarse.", 'evasivo': "Lo que hablo con él se queda entre los dos."}),
    ],
    'reemplazo': [
        ("Se fue {otro} y llegó {n}. ¿Viene a ocupar su lugar?",
         {'motivador': "Viene a hacer su propia historia. Tiene todo para lograrlo.", 'diplomatico': "Nadie reemplaza a nadie. {otro} dejó huella y {n} dejará la suya.",
          'provocador': "Viene a que nadie se acuerde de {otro}.", 'humilde': "Hay que darle tiempo. {otro} no era cualquiera."}),
        ("{n} llega con la sombra de {otro}. ¿No es mucha presión?",
         {'elogioso': "Tiene calidad de sobra. Por eso lo elegimos a él.", 'humilde': "Sí, y por eso pido paciencia. La presión la cargo yo.",
          'agresivo': "El que no aguante presión, que no juegue en {club}.", 'evasivo': "Pregúnteme en un par de meses."}),
    ],
    'salto': [
        ("Con {n}, ¿buscaban un salto de calidad en el puesto de {puesto}?",
         {'elogioso': "Exacto. Es de otro nivel y se va a notar.", 'humilde': "Buscábamos competencia. Lo demás lo dirá la cancha.",
          'provocador': "Los demás clubes deberían tomar nota.", 'diplomatico': "Suma, igual que {otro}. Los dos van a jugar."}),
        ("{n} parece un escalón por encima de {otro}. ¿Ya es titular?",
         {'elogioso': "Para eso vino. Los buenos juegan.", 'motivador': "El puesto está abierto. Que se lo peleen cada día.",
          'diplomatico': "{otro} se ganó mi respeto. Hay partidos para los dos.", 'agresivo': "Aquí nadie tiene el puesto regalado, y {otro} lo sabe."}),
    ],
    'repetido': [
        ("¿Por qué fichar a {n} si ya tenía a {otro} en esa posición?",
         {'motivador': "Porque la competencia nos hace mejores a todos.", 'diplomatico': "La temporada es larga. Los necesito a los dos.",
          'provocador': "Porque {otro} necesitaba que alguien lo despertara.", 'ironico': "Porque me salían baratas las camisetas de ese tamaño."}),
        ("Ya hay {cuantos} jugadores en el puesto de {puesto}. ¿Hacía falta {n}?",
         {'elogioso': "Un jugador así siempre hace falta.", 'humilde': "Puede que me equivoque, pero prefiero que sobre a que falte.",
          'agresivo': "El que no quiera pelear por su sitio puede hablar conmigo.", 'evasivo': "Las cuentas de la plantilla las hago yo."}),
    ],
    'joven': [
        ("{n} llega con {edad} años. ¿Es para ahora o para el futuro?",
         {'elogioso': "Tiene un talento enorme. Va a jugar antes de lo que creen.", 'humilde': "Hay que cuidarlo. Vamos paso a paso.",
          'motivador': "La edad no juega. Si entrena bien, va a la cancha.", 'evasivo': "Para cuando esté listo."}),
    ],
    'veterano': [
        ("{n} ya tiene {edad} años. ¿No es tarde para ficharlo?",
         {'elogioso': "Sabe más de fútbol que todos nosotros juntos.", 'diplomatico': "Aporta experiencia, y al vestuario le hacía falta.",
          'ironico': "Tranquilo, le compramos un bastón con el escudo.", 'humilde': "Es un riesgo y lo asumo. Creo que nos va a ayudar."}),
    ],
    'caro': [
        ("Pagaron {monto} por {n}. ¿Los vale?",
         {'elogioso': "Los vale. Y dentro de un año parecerá barato.", 'humilde': "Es mucho dinero. Nos toca demostrarlo en la cancha.",
          'provocador': "Hay clubes que miran precios. Nosotros miramos jugadores.", 'diplomatico': "La directiva hizo un gran esfuerzo y lo agradezco."}),
    ],
    'llega': [
        ("¿Qué le vio a {n} para traerlo de {de}?",
         {'elogioso': "Calidad y carácter. Lo seguíamos hace tiempo.", 'motivador': "Hambre. Es justo lo que busco en un jugador.",
          'diplomatico': "Que encaja con el grupo. Gracias a {de} por las facilidades.", 'evasivo': "Mírenlo jugar y me cuentan."}),
        ("{n} es cara nueva en {club}. ¿Qué le pide?",
         {'motivador': "Que disfrute y que se atreva. Confío en él.", 'humilde': "Que se adapte con calma. Los primeros meses cuestan.",
          'agresivo': "Que corra desde el primer día. Aquí no se viene de paseo.", 'evasivo': "Lo mismo que a todos."}),
    ],
    'se_va_figura': [
        ("¿Por qué dejó ir a {n}? Era de lo mejor que tenía.",
         {'humilde': "Duele. No lo quería perder, pero la oferta era muy buena.", 'diplomatico': "Le deseamos lo mejor. Fue una decisión del club y del jugador.",
          'provocador': "Nadie es más grande que {club}. Ni él.", 'motivador': "Porque confío en los que se quedan. Ahora les toca a ellos."}),
        ("La gente no entiende la salida de {n}. ¿Qué les dice?",
         {'humilde': "Que los entiendo. A mí también me costó.", 'motivador': "Que este grupo los va a volver a ilusionar.",
          'agresivo': "Que alienten y me dejen trabajar a mí.", 'evasivo': "Que el mercado es así."}),
    ],
    'sin_relevo': [
        ("Se fue {n} y no llegó nadie para su puesto. ¿Se quedó corto?",
         {'motivador': "Tengo gente en casa lista para dar el paso.", 'humilde': "Sí, nos falta uno. Lo estamos buscando.",
          'agresivo': "Pregúntele a quien firma los cheques.", 'evasivo': "Todavía no hay nada que contar."}),
    ],
    'al_rival': [
        ("{n} se fue a {a}, un rival de la misma liga. ¿No lo refuerza demasiado?",
         {'provocador': "Que lo disfruten. Cuando nos crucemos veremos quién ganó.", 'humilde': "Es un riesgo, sí. Pagaron lo que pedíamos.",
          'elogioso': "Se llevan a un gran profesional. Lo vamos a sufrir.", 'diplomatico': "El club decidió lo mejor para todos."}),
    ],
    'se_va': [
        ("¿Qué pasó con {n}? ¿Por qué salió del club?",
         {'diplomatico': "Buscaba más minutos y lo ayudamos. Todo en buenos términos.", 'humilde': "No le pude dar el lugar que merecía.",
          'provocador': "El que no suma, resta.", 'evasivo': "Ya es pasado. Hablemos del partido."}),
    ],
    'gratis': [
        ("{n} se fue libre y el club no recibió nada. ¿Fue un error?",
         {'humilde': "Sí. Debimos renovarlo a tiempo.", 'diplomatico': "Se buscó un acuerdo y no se pudo. Pasa en todos los clubes.",
          'agresivo': "Error es pagarle a alguien que no quiere estar.", 'evasivo': "De contratos habla la oficina."}),
    ],
    'muchos': [
        ("Ya van {cuantos} caras nuevas. ¿No son demasiados cambios?",
         {'motivador': "Vinieron a competir. Se van a entender rápido.", 'humilde': "Es un riesgo. Hay que armar el grupo de nuevo.",
          'provocador': "Demasiados para los rivales, puede ser.", 'ironico': "Por eso les puse el nombre en la espalda."}),
    ],
    'sin_fichar': [
        ("Cerró el mercado y {club} no fichó a nadie. ¿Por qué?",
         {'motivador': "Porque creo en los que tengo. No cambio a ninguno.", 'humilde': "Lo intentamos y no se pudo. Toca trabajar con lo que hay.",
          'agresivo': "Pregúntele a la directiva. Yo pedí refuerzos.", 'diplomatico': "Preferimos no gastar por gastar. El club está sano."}),
        ("Los demás se reforzaron y ustedes no. ¿No le preocupa?",
         {'motivador': "Me preocuparía no tener a este grupo.", 'provocador': "Que gasten ellos. Nosotros jugamos.",
          'humilde': "Un poco, sí. Las lesiones nos pueden complicar.", 'evasivo': "El mercado ya pasó."}),
    ],
    'sin_moverse': [
        ("El mercado está abierto y {club} no se mueve. ¿Van a llegar refuerzos?",
         {'motivador': "El mejor refuerzo es que este grupo siga junto.", 'humilde': "Buscamos, pero no es fácil. Ojalá llegue alguien.",
          'agresivo': "Llevo semanas pidiéndolos. No depende de mí.", 'evasivo': "Si llega alguien, se van a enterar."}),
    ],
}

# asunto -> tono -> qué mueve: n (moral del nombrado), otro (moral del compañero), plantel, aficion, directiva
_LLEGA = {'elogioso': {'otro': -2}, 'motivador': {'n': 2}, 'humilde': {'n': 1}, 'diplomatico': {'otro': 2},
          'provocador': {'n': 1, 'otro': -4}, 'agresivo': {'otro': -3}, 'ironico': {'n': -1, 'otro': -1}}
_SALE = {'humilde': {'aficion': .4}, 'provocador': {'aficion': -.5}, 'agresivo': {'aficion': -.4, 'directiva': -1},
         'motivador': {'plantel': 1}, 'elogioso': {'aficion': .3}, 'evasivo': {'aficion': -.2}}
EFECTOS = {
    'negocia': {'elogioso': {'otro': -3, 'aficion': .3}, 'motivador': {'aficion': .3}, 'humilde': {'otro': 3}, 'evasivo': {}},
    'renueva': {'elogioso': {'aficion': .2}, 'motivador': {'n': 3}, 'humilde': {'n': 3}, 'provocador': {'n': -5}, 'agresivo': {'n': -4}, 'evasivo': {'n': -1}},
    'rechazo': {'elogioso': {'aficion': .3}, 'motivador': {'n': 2}, 'humilde': {'n': 3}, 'agresivo': {'n': -4}, 'provocador': {'aficion': .4}, 'evasivo': {}},
    'muchos': {'motivador': {'plantel': 1}, 'humilde': {'aficion': .2}},
    'sin_fichar': {'motivador': {'plantel': 2}, 'humilde': {'aficion': .3}, 'agresivo': {'directiva': -3, 'aficion': .4}, 'diplomatico': {'directiva': 1},
                   'provocador': {'plantel': 1, 'aficion': -.3}, 'evasivo': {'aficion': -.3}},
    'sin_moverse': {'motivador': {'plantel': 2}, 'humilde': {'plantel': -1, 'aficion': .2}, 'agresivo': {'directiva': -3, 'aficion': .3}, 'evasivo': {'aficion': -.2}},
    **{k: _LLEGA for k in ('salto', 'repetido')},
    **{k: {**_LLEGA, 'elogioso': {}, 'diplomatico': {'n': 1}, 'agresivo': {'n': -2}} for k in ('reemplazo', 'joven', 'veterano', 'caro', 'llega')},      # sin nadie más a quien molestar
    **{k: _SALE for k in ('se_va_figura', 'sin_relevo', 'al_rival', 'se_va', 'gratis')},
}


def _corto(nombre: str) -> str:
    """El apellido, como lo diría un periodista."""
    return nombre.split(' ', 1)[-1] if ' ' in nombre else nombre


def _hoy(estado: dict) -> Optional[datetime.date]:
    from alpha_football.correo import _hoy_iso
    return _fecha(_hoy_iso(estado))


def _fecha(t) -> Optional[datetime.date]:
    try:
        return datetime.date.fromisoformat(str(t))
    except ValueError:
        return None


def _pases(estado: dict, mio: str, dias: int = DIAS_VIGENTE) -> list:
    """Tus pases del primer equipo de los últimos `dias` días, del más nuevo al más viejo. Los guardados viejos no traen el puesto."""
    hoy, out = _hoy(estado), []
    for h in reversed((estado.get('datos_carrera') or {}).get('historial_pases') or []):
        f = _fecha(h.get('fecha'))
        if h.get('propio') and not h.get('cantera') and hoy and f and 0 <= (hoy - f).days <= dias and mio in (h.get('de'), h.get('a')):
            out.append({'monto': 0, 'media': 0, 'jugador': '', 'de': '', 'a': '', **h, 'puesto': h.get('puesto') or h.get('posicion') or ''})
    return out


def _se_filtro(estado: dict, t: dict, media: int) -> bool:
    """Si la prensa se enteró de esa negociación: siempre la misma respuesta para el mismo trato."""
    p = FILTRA_FAMOSO if media >= FAMOSO else FILTRA
    return random.Random(f"filtra|{t.get('jugador')}|{t.get('fecha')}|{estado.get('temporada', 1)}").random() < p


def _del_puesto(mi, puesto: str, menos: str = '') -> list:
    from alpha_football.posiciones import puesto_de
    return sorted((j for j in mi.jugadores if puesto_de(j) == puesto and j.nombre_completo != menos), key=lambda j: -j.overall)


def asuntos(estado: dict) -> list:
    """Lo que la prensa puede preguntarte hoy sobre tu mercado, de lo más jugoso a lo menos:
    [{'clave', 'tema', 'datos' (marcas), 'n_id', 'otro_id'}]."""
    mi = estado.get('mi_equipo')
    if mi is None or not getattr(mi, 'jugadores', None):
        return []
    from alpha_football.negociacion import _dinero as dinero
    from alpha_football.posiciones import PUESTOS, puesto_de
    from alpha_football import tratos as T
    temp, out = T._temporada(estado), []
    plantel = {j.nombre_completo: j for j in mi.jugadores}

    def pon(tema: str, clave: str, quien=None, companero=None, **datos) -> None:
        datos = {k: str(v) for k, v in datos.items() if v not in (None, '')}
        if datos.get('puesto') in PUESTOS:
            datos['puesto'] = PUESTOS[datos['puesto']][0].lower()
        if companero is not None and 'otro' not in datos:
            datos['otro'] = _corto(companero.nombre_completo)
        out.append({'clave': f"{temp}|{clave}", 'tema': tema, 'datos': datos, 'n_id': getattr(quien, 'id', None), 'otro_id': getattr(companero, 'id', None)})

    # 1. lo que estás negociando
    for t in reversed((estado.get('datos_carrera') or {}).get('tratos') or []):
        if t.get('mio') != mi.nombre or t.get('temporada') != temp:
            continue
        nombre, modo = t['jugador'], t['modo']
        if modo == 'fichaje' and t['estado'] in T.VIVOS and t.get('club'):
            j = _de_club(estado, t)
            if j is not None and _se_filtro(estado, t, j.overall):
                pon('negocia', f"negocia|{nombre}", j, next(iter(_del_puesto(mi, puesto_de(j))), None), n=_corto(nombre), de=t['club'], puesto=puesto_de(j))
        elif modo == 'renovar' and t['estado'] in T.VIVOS and nombre in plantel:
            pon('renueva', f"renueva|{nombre}", plantel[nombre], n=_corto(nombre))
        elif modo == 'venta' and t['estado'] == 'caido' and t.get('nota') == "Le dijiste que no." and nombre in plantel and t.get('club'):
            f, hoy = _fecha(t.get('fecha')), _hoy(estado)
            if f and hoy and (hoy - f).days <= DIAS_VIGENTE:
                pon('rechazo', f"rechazo|{nombre}|{t['club']}", plantel[nombre], n=_corto(nombre), a=t['club'])

    # 2. quién llegó y quién se fue
    pases = _pases(estado, mi.nombre)
    llegan, salen = [h for h in pases if h['a'] == mi.nombre], [h for h in pases if h['de'] == mi.nombre]
    liga = {e.nombre for e in getattr(estado.get('liga'), 'equipos', None) or []}
    figuras = sorted((j.overall for j in mi.jugadores), reverse=True)[:5]
    for h in llegan:
        j = plantel.get(h['jugador'])
        if j is None:                                       # llegó y ya no está
            continue
        h['puesto'] = puesto_de(j) if h['puesto'] not in PUESTOS else h['puesto']
        rivales = _del_puesto(mi, h['puesto'], h['jugador'])
        ido = next((s for s in salen if s['puesto'] == h['puesto'] and s['jugador'] != h['jugador']), None)
        mejor = rivales[0] if rivales else None
        datos = dict(n=_corto(h['jugador']), de='' if str(h['de']).startswith('Libre') else h['de'], puesto=h['puesto'], edad=j.edad, monto=dinero(h['monto']))
        otro, extra = mejor, {}
        if ido is not None and ido['media'] >= h['media'] - 6:
            tema, otro, extra = 'reemplazo', None, {'otro': _corto(ido['jugador'])}
        elif mejor is not None and j.overall >= mejor.overall + SALTO:
            tema = 'salto'
        elif len(rivales) >= 2 or (mejor is not None and j.overall >= mejor.overall - CERCA):
            tema, extra = 'repetido', {'cuantos': len(rivales) + 1}
        elif h['monto'] and h['monto'] >= max((x['monto'] for x in pases), default=0) and len(llegan) > 1:
            tema = 'caro'
        elif j.edad <= JOVEN:
            tema = 'joven'
        elif j.edad >= VETERANO:
            tema = 'veterano'
        else:
            tema = 'llega'
        if tema in ('caro', 'joven', 'veterano', 'llega'):      # aquí no se habla de nadie más
            otro = None
        pon(tema, f"llega|{h['jugador']}|{h['fecha']}", j, otro, **datos, **extra)
    for h in salen:
        datos = dict(n=_corto(h['jugador']), puesto=h['puesto'])
        relevo = any(x['puesto'] == h['puesto'] for x in llegan)
        if str(h['a']).startswith('Libre'):
            tema = 'gratis' if 'fin de contrato' in h['a'] else 'se_va'
        elif figuras and h['media'] >= figuras[-1]:
            tema = 'se_va_figura'
        elif h['a'] in liga:
            tema = 'al_rival'
        elif h['puesto'] in PUESTOS and not relevo and len(_del_puesto(mi, h['puesto'])) < 2:
            tema = 'sin_relevo'
        else:
            tema = 'se_va'
        pon(tema, f"sale|{h['jugador']}|{h['fecha']}", **datos, a='' if str(h['a']).startswith('Libre') else h['a'])

    # 3. la ventana entera
    ventana, abierta, dias, desde = _ventana(estado)
    if ventana:
        hoy = _hoy(estado)
        nuevos = [h for h in _pases(estado, mi.nombre, (hoy - desde).days) if h['a'] == mi.nombre] if hoy else []      # de esta ventana
        if len(nuevos) >= MUCHOS:
            pon('muchos', f"muchos|{ventana}", cuantos=len(nuevos))
        elif not nuevos and not abierta and dias <= DIAS_SIN_FICHAR:
            pon('sin_fichar', f"sin_fichar|{ventana}")
        elif not nuevos and abierta and dias >= 14:
            pon('sin_moverse', f"sin_moverse|{ventana}")
    return out


def _de_club(estado: dict, t: dict):
    """El jugador de otro club de un trato, si sigue ahí."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    for liga, _t, _d in ligas_de_la_partida(estado):
        for e in liga.equipos:
            if e.nombre == t.get('club'):
                return next((j for j in e.jugadores if j.nombre_completo == t['jugador']), None)
    return None


def _ventana(estado: dict) -> tuple:
    """(clave, si está abierta, días que lleva abierta o cerrada, cuándo abrió) de la última ventana que empezó."""
    from alpha_football import temporada as TP
    from alpha_football.market import _con_fechas
    if not _con_fechas(estado):
        return '', False, 0, None
    h = TP.fecha(estado)
    empezadas = [(a, b, n) for n, (a, b) in TP.ventanas(estado).items() if a <= h]
    if not empezadas:
        return '', False, 0, None
    a, b, n = max(empezadas)
    abierta = TP.ventana_actual(estado) == n
    return n, abierta, (h - a).days if abierta else max(0, (h - b).days), a


# ════════════════════════════════════════════════════════════ la pregunta
def _memoria(pr: dict) -> dict:
    m = pr.get('mercado')
    if not isinstance(m, dict):
        m = pr['mercado'] = {}
    if not isinstance(m.get('hechas'), dict):
        m['hechas'] = {}                    # {clave del asunto: rueda en la que salió}
    if not isinstance(m.get('guinos'), dict):
        m['guinos'] = {}                    # {jugador que quieres: [× sueldo, temporada]}
    return m


def pregunta(estado: dict, pr: dict, rueda: str, club: str) -> Optional[dict]:
    """La pregunta de mercado de esta rueda (siempre la misma para la misma rueda), o None. Un asunto no se repite en otra."""
    try:
        hechas = _memoria(pr)['hechas']
        for a in asuntos(estado):
            if hechas.get(a['clave'], rueda) != rueda:
                continue
            azar = random.Random(f"{rueda}|{a['clave']}")
            marcas = {**a['datos'], 'club': club}
            sirven = []
            for texto, respuestas in BANCO[a['tema']]:
                try:
                    sirven.append((texto.format(**marcas), {k: v.format(**marcas) for k, v in respuestas.items()}))
                except KeyError:            # le falta un dato (por ejemplo, llegó libre y no hay club de origen)
                    continue
            if not sirven:
                continue
            texto, respuestas = azar.choice(sirven)
            hechas[a['clave']] = rueda
            for vieja in list(hechas)[:-RECUERDA]:
                del hechas[vieja]
            propio = a['tema'] in ('renueva', 'rechazo') or a['clave'].split('|')[1] == 'llega'      # el elogio es para él
            return {'texto': texto, 'respuestas': respuestas, 'usa_jugador': False,
                    'de': {'jugador': a['datos'].get('n', ''), 'jugador_id': a['n_id']} if propio else {},
                    'mercado': {'tema': a['tema'], 'n_id': a['n_id'], 'otro_id': a['otro_id'], 'n': a['datos'].get('n', ''),
                                'quien': _entero(estado, a)}}
    except Exception as e:
        logger.error(f"prensa: no se pudo armar la pregunta de mercado: {e}", exc_info=True)
    return None


def _entero(estado: dict, a: dict) -> str:
    return a['clave'].split('|')[2] if a['tema'] == 'negocia' else ''


# ════════════════════════════════════════════════════════════ lo que cambia tu respuesta
def aplicar(estado: dict, conf: dict, tono: str, moral, popularidad, confianza) -> tuple:
    """(textos, afición, directiva): aplica lo que tu respuesta le hace a la gente nombrada. `moral`, `popularidad` y
    `confianza` son las de prensa_efectos, con sus topes por rueda."""
    m = (conf.get('pregunta') or {}).get('mercado')
    if not isinstance(m, dict):
        return [], 0.0, 0
    mi, textos, aficion, directiva = estado.get('mi_equipo'), [], 0.0, 0
    plantel = list(getattr(mi, 'jugadores', None) or [])
    mueve = EFECTOS.get(m['tema'], {}).get(tono, {})
    for quien in ('n', 'otro'):
        j = next((x for x in plantel if x.id == m.get(quien + '_id')), None) if m.get(quien + '_id') is not None else None
        real = moral(conf, j, mueve[quien]) if j is not None and mueve.get(quien) else 0
        if real:
            textos.append(f"{_corto(j.nombre_completo)} {'lo agradece' if real > 0 else 'lo toma a mal'}")
    if mueve.get('plantel'):
        for j in plantel:
            moral(conf, j, mueve['plantel'])
        textos.append("Los que están se sienten respaldados" if mueve['plantel'] > 0 else "Los que están sienten que no alcanzan")
    if mueve.get('aficion'):
        aficion = popularidad(estado, mueve['aficion'], conf)
        if aficion:
            textos.append("A la afición le gusta la respuesta" if aficion > 0 else "A la afición no le gusta la respuesta")
    if mueve.get('directiva'):
        directiva = confianza(estado, mueve['directiva'], conf)
        if directiva:
            textos.append("La directiva lo agradece" if directiva > 0 else "A la directiva no le gusta que la señales")
    if m['tema'] == 'negocia' and tono in GUINO and m.get('quien'):
        from alpha_football.prensa_efectos import _datos
        _memoria(_datos(estado))['guinos'][m['quien']] = [GUINO[tono], int(estado.get('temporada', 1) or 1)]
        textos.append(f"{m['n']} te oyó: {'pedirá menos sueldo' if GUINO[tono] < 1 else 'pedirá más sueldo'}")
    return textos, aficion, directiva


def exigencia(estado: Optional[dict], jugador) -> float:
    """Por cuánto se multiplica el sueldo que te pide un jugador por lo que dijiste de él en la rueda de prensa."""
    try:
        g = ((((estado or {}).get('datos_carrera') or {}).get('prensa') or {}).get('mercado') or {}).get('guinos') or {}
        factor, temp = g.get(jugador.nombre_completo, (1.0, 0))
        return float(factor) if temp == int((estado or {}).get('temporada', 1) or 1) else 1.0
    except Exception as e:
        logger.error(f"prensa: no se pudo leer lo dicho de un jugador: {e}")
        return 1.0


def pista(conf: dict, tono: str) -> list:
    """Hasta dos avisos cortos de lo que esa respuesta mueve de verdad, primero los riesgos ([] si nada)."""
    m = (conf.get('pregunta') or {}).get('mercado')
    if not isinstance(m, dict):
        return []
    mueve = EFECTOS.get(m['tema'], {}).get(tono, {})
    n, otro, plantel, aficion, directiva = (mueve.get(k, 0) for k in ('n', 'otro', 'plantel', 'aficion', 'directiva'))
    n, otro = n if m.get('n_id') is not None else 0, otro if m.get('otro_id') is not None else 0
    guino = GUINO.get(tono, 1) if m['tema'] == 'negocia' else 1
    avisos = [(guino > 1, f"{m['n']} pedirá más sueldo"), (otro < 0, "Riesgo: molesta al del puesto"), (n < 0, f"Riesgo: molesta a {m['n']}"),
              (plantel < 0, "Riesgo: desanima al plantel"), (directiva < 0, "Riesgo: molesta a la directiva"), (aficion < 0, "Riesgo: molesta a la afición"),
              (guino < 1, f"{m['n']} pedirá menos sueldo"), (plantel > 0, "Anima al plantel"), (n > 0, f"Le gusta a {m['n']}"),
              (otro > 0, "Tranquiliza al del puesto"), (directiva > 0, "Le gusta a la directiva"), (aficion > 0, "Le gusta a la afición")]
    return [texto for pasa, texto in avisos if pasa][:2]
