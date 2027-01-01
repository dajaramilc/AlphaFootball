# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Conversaciones del vestuario (chats de celular)
40 decisiones que entran al sorteo de siempre (eventos.sortear) y 30 charlas sueltas que reaccionan a lo que
pasó de verdad (0 a 2 por jornada). Cada mensaje trae 'contacto', 'globos' y, en su 'evento', lo que escribes
tú ('digo') y lo que te contestan ('contesta'). La última opción de cada decisión es quedarte callado.
Las charlas sin responder se cierran solas "en visto" y no cuentan como pendientes. Sin UI.
"""
from __future__ import annotations

import logging
import random
from datetime import date

from alpha_football import capitan
from alpha_football import correo as C

logger = logging.getLogger(__name__)

PESOS_CUANTAS = (0.2, 0.55, 0.25)     # 0, 1 o 2 charlas por jornada
ENFRIAMIENTO_CHARLA = 12              # cierres de jornada sin repetir la misma charla
VISTO = "DEJAR EN VISTO"


def _nom(j) -> str:
    from alpha_football.eventos import _nom as nom
    return nom(j)


# ════════════════════════════════════════════════════════════ quién escribe
def _jug(filtro=lambda j: True):
    def elige(e, r):
        from alpha_football import eventos as E
        return E._uno(e, r, filtro)
    return elige


def _joven(e, r):
    return _jug(lambda j: int(j.edad) <= 22)(e, r)


def _veterano(e, r):
    return _jug(lambda j: int(j.edad) >= 31)(e, r)


def _suplente(e, r):
    return _jug(lambda j: int(getattr(j, 'jornadas_sin_jugar', 0) or 0) >= 2)(e, r)


def _capi(e, r):
    from alpha_football import eventos as E
    cap = capitan.de(e.get('mi_equipo')) if e.get('mi_equipo') is not None else None
    return [cap] if cap is not None and any(cap is j for j in E._disp(e)) else None


def _lesionado(e, r):
    from alpha_football import eventos as E
    c = [j for j in E._plantel(e) if int(getattr(j, 'lesion_dias', 0) or 0) > 0]
    return [r.choice(c)] if c else None


def _figura(e, r):
    from alpha_football import eventos as E
    return E._figura(e, r)


def _extranjero(e, r):
    from alpha_football import eventos as E
    return E._extranjero(e, r)


def _delanteros(e, r):
    from alpha_football import eventos as E
    return E._dos(e, r, lambda j: j.posicion == 'DEL', lambda j: j.posicion in ('DEL', 'MED'))


def _rival_de_chat(e: dict, r: random.Random) -> tuple:
    """(nombre del DT, club) de otro club de tu liga, con el DT que tiene en la partida."""
    liga, mi = e.get('liga'), e.get('mi_equipo')
    otros = [x for x in getattr(liga, 'equipos', []) or [] if mi is None or x.id != mi.id]
    if not otros:
        return "Un colega", "otro club"
    club = r.choice(otros)
    nombre = ''
    try:
        from alpha_football import entrenadores as EN
        nombre = str((EN.dt_de(e, club) or {}).get('nombre') or '')
    except Exception as ex:
        logger.debug(f"chats: no se pudo leer el DT rival: {ex}")
    return nombre or f"DT de {club.nombre}", club.nombre


def _contacto(e: dict, quien: str, prot: list, r: random.Random) -> tuple:
    """(contacto, jugador que firma o None, nombre del club rival)."""
    j = prot[0] if prot else None
    nom = _nom(j) if j is not None else ''
    if quien == 'jugador':
        mi = e.get('mi_equipo')
        rol = "Capitán" if mi is not None and capitan.de(mi) is j else \
            {'POR': "Portero", 'DEF': "Defensa", 'MED': "Volante", 'DEL': "Delantero"}.get(j.posicion, "Jugador")
        return {'clave': f"jugador:{j.id}:{nom}", 'nombre': nom, 'rol': rol}, j, ''
    if quien == 'rep':
        return {'clave': f"rep:{nom}", 'nombre': f"Representante de {nom}", 'rol': "Representante"}, None, ''
    if quien == 'mama':
        return {'clave': f"familia:{j.id}", 'nombre': f"Mamá de {nom}", 'rol': "Familia"}, None, ''
    if quien == 'dt':
        nombre, club = _rival_de_chat(e, r)
        return {'clave': f"dt:{nombre}", 'nombre': nombre, 'rol': f"DT de {club}"}, None, club
    fijos = {'utilero': ("El utilero", "Utilería"), 'presidente': ("El presidente", "Presidente"),
             'hincha': ("Número desconocido", "Hincha"), 'familia': ("Mamá", "Tu familia")}
    nombre, rol = fijos[quien]
    return {'clave': quien, 'nombre': nombre, 'rol': rol}, None, ''


# ════════════════════════════════════════════════════════════ armado del mensaje
def _texto(t: str, e: dict, prot: list, club_rival: str) -> str:
    from alpha_football import eventos as E
    mi = e.get('mi_equipo')
    t = t.replace('{rival}', club_rival or "el rival")
    if prot:
        return E._fmt(t, e, prot)
    return t.format(club=getattr(mi, 'nombre', 'el club'), dt=(str(e.get('dt_nombre', '') or '').split() or ['míster'])[-1])


def enviar(estado: dict, ev: dict, prot: list, rng: random.Random, charla: bool = False, contacto_datos=None) -> dict:
    """Manda el chat de `ev` y le pone su evento. Devuelve el mensaje."""
    contacto, firmante, rival = contacto_datos or _contacto(estado, ev['quien'], prot, rng)
    if charla and ev['quien'] != 'dt':
        rival = _ultimo(estado).get('rival', rival)
    forma = rng.choice(ev['formas'])
    globos = [_texto(g, estado, prot, rival) for g in forma]
    asunto = f"{contacto['nombre']}: {_texto(ev['tema'], estado, prot, rival)}"
    if len(asunto) > 80:
        asunto = contacto['nombre'][:80]
    msg = C.enviar(estado, 'presidente' if ev['quien'] == 'presidente' else 'jugador', asunto, "\n".join(globos),
                   firma=contacto['nombre'], jugador=firmante)
    msg['canal'] = 'mensaje'
    msg['contacto'] = contacto
    msg['globos'] = globos
    if ev.get('foto'):
        msg['foto'] = ev['foto']
    ids = [j.id for j in prot]
    msg['evento'] = {'id': ev['id'], 'protagonistas': ids, 'nombres': [_nom(j) for j in prot],
                     'opciones': [o['texto'] for o in ev['opciones']], 'resuelto': None, 'resumen': [],
                     'digo': [_texto(o['digo'], estado, prot, rival) if o['digo'] else '' for o in ev['opciones']],
                     'contesta': [[_texto(g, estado, prot, rival) for g in o['contesta']] for o in ev['opciones']]}
    if charla:
        msg['evento']['charla'] = True
    return msg


def _o(texto: str, efectos: list, digo: str, contesta: list, titular: str = '', noticia: str = '') -> dict:
    op = {'texto': texto, 'efectos': efectos, 'digo': digo, 'contesta': contesta}
    if titular:
        op.update(titular=titular, noticia=noticia)
    return op


def _visto(efectos: list, contesta: list, titular: str = '', noticia: str = '') -> dict:
    return _o(VISTO, list(efectos) + [('texto', "Lo dejaste en visto.")], '', contesta, titular, noticia)


def _d(ident: str, quien: str, elige, tema: str, formas: list, opciones: list, peso: int = 4, foto: str = '') -> dict:
    """Una decisión con la forma de los eventos de siempre. `defecto` = la última: quedarte callado."""
    return {'id': ident, 'quien': quien, 'elige': elige, 'tema': tema, 'formas': formas, 'opciones': opciones,
            'peso': peso, 'defecto': len(opciones) - 1, 'remitente': 'jugador', 'foto': foto}


# ════════════════════════════════════════════════════════════ 40 decisiones
DECISIONES: list = [
    _d('chat_grupo_equivocado', 'jugador', _joven, "mensaje al grupo equivocado", [
        ["míster ese audio no era para usted", "era para el grupo de los muchachos jaja", "no lo escuche porfa"],
        ["profe ignore todo lo de arriba", "me equivoqué de chat", "y sí, dije que el trote es castigo"],
        ["ay no", "le mandé un meme suyo al chat suyo", "juro que era de cariño"],
    ], [
        _o("REÍRSE", [('moral', 'j', 4)], "jaja tranquilo, yo también tengo memes míos",
           ["menos mal", "es usted un crack"], "{j} se equivoca de chat",
           "{j} confundió los chats y el técnico de {club} lo tomó con humor."),
        _o("SERMÓN", [('moral', 'j', -3), ('progreso', 'j', 0.1)], "revise bien a quién le escribe. Mañana llega media hora antes",
           ["sí señor", "media hora antes, anotado"], "{j}, regañado por un audio",
           "El técnico de {club} le puso tarea extra a {j} tras un mensaje que no iba para él."),
        _visto([('moral', 'j', -2)], ["...", "me dejó en visto, la cagada fue grande"], "{j} espera respuesta",
               "El técnico de {club} ni contestó el mensaje que {j} mandó por error."),
    ], foto='meme'),
    _d('chat_penal_mio', 'jugador', _joven, "el próximo penal", [
        ["míster el próximo penal lo pido yo", "lo he practicado toda la semana", "tengo la esquina de arriba"],
        ["profe confíe en mí", "si hay penal, déjeme", "no se me mueve un pelo"],
        ["le tengo una propuesta", "penal para mí", "y si lo fallo le lavo el carro"],
    ], [
        _o("PRACTICAR MÁS", [('progreso', 'j', 0.2), ('energia', 'j', -6), ('moral', 'j', 2)],
           "primero cincuenta penales después del entreno", ["va, los que quiera", "me quedo hasta que oscurezca"],
           "{j} practica penales", "{j} quiere ser el cobrador y se quedó practicando tras el entrenamiento."),
        _o("BAJARLE EL TONO", [('moral', 'j', -3)], "los penales se ganan, no se piden", ["está bien", "ya me los ganaré"],
           "{j} tendrá que esperar los penales", "El técnico de {club} le frenó las ganas de cobrar a {j}."),
        _o("DARLE ALAS", [('moral', 'j', 6), ('moral', 'otros:2', -2)], "me gusta esa seguridad, cuente conmigo",
           ["¡grande míster!", "ya me veo celebrando"], "{j} se adueña de los penales",
           "La confianza del técnico de {club} en {j} no cayó igual a todos en el vestuario."),
        _visto([('moral', 'j', -3)], ["ok", "lo tomo como un no"], "{j}, sin respuesta del penal",
               "El pedido de {j} quedó en el aire en {club}."),
    ], foto='pelota'),
    _d('chat_baile_derrota', 'jugador', _joven, "video bailando", [
        ["míster ya vio el video?", "subí un bailecito del bus", "era para animar, lo juro"],
        ["profe antes de que se lo manden", "sí, soy yo bailando", "y sí, fue después de perder"],
        ["me están destrozando en redes", "por un baile de 12 segundos", "qué hago"],
    ], [
        _o("QUE LO BORRE", [('moral', 'j', -2), ('confianza', None, 2)], "bórrelo y no dé explicaciones",
           ["borrado", "ya no queda ni la sombra"], "{j} borra el video de la polémica",
           "{club} pidió calma y {j} retiró el baile que había subido."),
        _o("BAILAR CON ÉL", [('moral', 'j', 5), ('moral', 'plantel', 1), ('confianza', None, -3)],
           "la próxima me avisa, yo también sé bailar", ["NOOO jaja", "eso lo tengo que ver"],
           "El DT defiende el baile de {j}", "«Que bailen, que así se les quita la bronca», bromearon en {club}."),
        _visto([('moral', 'j', -3), ('confianza', None, -2)], ["me dejó en visto", "eso es peor que el regaño"],
               "El video de {j} sigue rodando", "Nadie en {club} aclaró nada sobre el video de {j}."),
    ], foto='meme'),
    _d('chat_examen', 'jugador', _joven, "tengo un examen", [
        ["míster mañana tengo examen", "de la academia", "llego tarde, si me deja"],
        ["profe mi mamá me mata si pierdo la materia", "es a la hora del entreno", "me da permiso?"],
        ["tengo un lío", "examen final el mismo día", "no he estudiado nada, para qué le miento"],
    ], [
        _o("PRIMERO EL ESTUDIO", [('moral', 'j', 5), ('energia', 'j', -4)], "vaya y apruebe, el balón no se va",
           ["gracias!", "si apruebo le invito un helado"], "{j} falta por un examen",
           "{club} le dio permiso a {j} para presentar su examen."),
        _o("ENTRENAR PRIMERO", [('moral', 'j', -4), ('progreso', 'j', 0.15)], "entrene primero y estudie después",
           ["uff", "bueno, estudio en el bus"], "{j} se queda sin permiso",
           "El técnico de {club} no liberó a {j} para su examen."),
        _visto([('moral', 'j', -3)], ["ya entendí", "me la juego sin permiso"], "El examen de {j}, sin respuesta",
               "{j} esperó una respuesta que no llegó."),
    ]),
    _d('chat_boda', 'jugador', _jug(), "permiso para una boda", [
        ["míster se casa mi primo", "cae en día de partido", "yo soy el padrino, imagínese"],
        ["profe tengo una boda familiar", "llevo el anillo, no puedo faltar", "me da permiso?"],
        ["le pido algo raro", "se casa mi mejor amigo de toda la vida", "y me toca hablar en la fiesta"],
    ], [
        _o("DAR PERMISO", [('lesion', 'j', 1), ('moral', 'j', 12)], "vaya, y coma torta por mí",
           ["se la guardo jaja", "nunca lo voy a olvidar"], "{j} se va de boda",
           "{club} le dio permiso a {j} para una boda familiar."),
        _o("NEGARLO", [('moral', 'j', -9), ('confianza', None, 2)], "no puedo, necesito el equipo completo",
           ["entiendo", "mi tía no lo va a entender"], "{j} no irá a la boda",
           "El técnico de {club} no soltó a {j}, que quería asistir a una boda."),
        _o("IR Y VOLVER", [('energia', 'j', -15), ('moral', 'j', 4)], "vaya a la ceremonia y vuelva temprano",
           ["trato hecho", "cero brindis, lo juro"], "{j} va a la boda y vuelve",
           "{j} fue a la ceremonia y volvió para entrenar en {club}."),
        _visto([('moral', 'j', -5)], ["sigo esperando", "la tarjeta de invitación también"],
               "{j}, sin respuesta para la boda", "El permiso de {j} quedó sin contestar."),
    ], foto='avion'),
    _d('chat_apuesta_goles', 'jugador', _delanteros, "apuesta de goles", [
        ["míster aposté con {j2}", "el que meta más goles este mes gana", "el otro paga la cena"],
        ["profe avísele a {j2} que lo tengo medido", "apostamos por goles", "usted de juez"],
        ["hicimos una apuesta {j2} y yo", "el que menos marque carga los balones", "nos aprueba?"],
    ], [
        _o("ARBITRAR", [('forma', 'j', 7.5), ('forma', 'j2', 7.5), ('moral', 'plantel', 1)], "yo llevo la cuenta, sin trampas",
           ["así sí es serio", "prepare la libreta"], "{j} apuesta goles",
           "El técnico de {club} quedó de juez en la apuesta de {j} y {j2}."),
        _o("PROHIBIRLA", [('moral', 'j', -3), ('moral', 'j2', -3), ('confianza', None, 2)], "aquí se juega en equipo, sin apuestas",
           ["qué aburrido", "ya le aviso al otro"], "Se acabó la apuesta de {j}",
           "El técnico de {club} cortó la apuesta de goles entre {j} y {j2}."),
        _o("SUMAR PASES", [('moral', 'j', 2), ('moral', 'j2', 2), ('progreso', 'j2', 0.15)], "cuentan goles y asistencias, o nada",
           ["eso es más justo", "le doy un pase y me cobra"], "La apuesta de {j} suma pases",
           "En {club} la apuesta entre {j} y {j2} ahora premia las asistencias."),
        _visto([('moral', 'j', -2)], ["lo tomamos como un sí", "que gane el mejor"], "{j} apuesta sin árbitro",
               "{j} y {j2} siguen su apuesta sin que nadie diga nada."),
    ], foto='pelota'),
    _d('chat_asesor', 'jugador', _veterano, "soy su asesor táctico", [
        ["míster tengo una idea", "cuando ataquen por la banda cerramos con tres", "lo dibujé en una servilleta"],
        ["le voy a ser franco", "llevo años en esto", "déjeme aportar en la pizarra"],
        ["profe anoche no dormí", "y armé una jugada de córner", "se llama la gallina ciega"],
    ], [
        _o("ESCUCHARLO", [('moral', 'j', 6), ('progreso', 'j', 0.15)], "traiga la servilleta, la miramos juntos",
           ["sabía que usted era distinto", "la tengo plastificada"], "{j} aporta en la pizarra",
           "El técnico de {club} escuchó las ideas tácticas del veterano {j}."),
        _o("AGRADECER Y YA", [('moral', 'j', -2)], "gracias, pero la pizarra es mía",
           ["entendido", "guardo la servilleta"], "{j} se queda sin ser asesor",
           "En {club} agradecieron las ideas de {j}, sin sumarlas."),
        _visto([('moral', 'j', -3)], ["ni un audio", "me la llevo a otro equipo jaja"], "La jugada de {j} no tuvo eco",
               "La jugada secreta de {j} no tuvo eco en {club}."),
    ]),
    _d('chat_guayos_talla', 'jugador', _jug(), "me cambiaron los guayos", [
        ["míster me cambiaron los guayos", "por unos talla 36", "yo calzo 43, esto es una burla"],
        ["profe alguien jugó conmigo", "mis guayos aparecieron en el baño", "llenos de crema de afeitar"],
        ["me robaron los guayos", "y me dejaron unos de niño con luces", "sospecho de todos"],
    ], [
        _o("PAGAR UNOS NUEVOS", [('dinero', 'plantel', -0.002), ('moral', 'j', 4)], "el club le compra otros",
           ["míster lo quiero", "si son iguales lo beso"], "Guayos nuevos para {j}",
           "Una broma dejó sin guayos a {j} y el club pagó otros."),
        _o("BROMA ES BROMA", [('moral', 'j', -4), ('moral', 'plantel', 3)], "juegue con los de la broma y demuéstrelo",
           ["no puede ser", "mis pies no caben ahí jaja"], "Siguen las bromas con {j}",
           "En {club} la broma de los guayos siguió adelante."),
        _o("BUSCAR AL AUTOR", [('moral', 'j', 3), ('moral', 'plantel', -2)], "el que fue paga el desayuno",
           ["justicia!", "ya tengo tres sospechosos"], "Investigan la broma a {j}",
           "El técnico de {club} buscó al autor de la broma a {j}."),
        _visto([('moral', 'j', -3)], ["nadie me ayuda", "entreno en chanclas"], "{j} entrena en chanclas",
               "{j} reclamó sus guayos y nadie contestó."),
    ], foto='botin'),
    _d('chat_veterano_descanso', 'jugador', _veterano, "las piernas no dan", [
        ["míster las piernas me pesan", "hoy entreno suave, si le parece", "ya no tengo 20"],
        ["le digo la verdad", "mi rodilla cruje como pan tostado", "necesito aflojar"],
        ["profe a mi edad uno se cuida", "déjeme hacer gimnasia en el agua", "y llego entero al partido"],
    ], [
        _o("AFLOJAR", [('energia', 'j', 20), ('moral', 'j', 4), ('moral', 'otros:2', -1)], "hágale suave, lo necesito el domingo",
           ["gracias míster", "llego como nuevo"], "{j} entrena aparte",
           "El veterano {j} bajó la carga por pedido propio."),
        _o("IGUAL QUE TODOS", [('energia', 'j', -10), ('moral', 'j', -4), ('confianza', None, 2)], "aquí todos hacen el mismo circuito",
           ["sí señor", "después no pregunte por qué cojeo"], "Sin privilegios para {j}",
           "El técnico de {club} no aflojó la carga del veterano {j}."),
        _visto([('moral', 'j', -3)], ["me voy a la camilla", "que me contesten allá"], "{j}, sin respuesta en la camilla",
               "La petición de {j} quedó sin contestar."),
    ]),
    _d('chat_veterano_renovar', 'jugador', _veterano, "hablemos de mi contrato", [
        ["míster yo aquí quiero retirarme", "pero el sueldo se quedó atrás", "podemos conversar?"],
        ["le hablo como un viejo conocido", "merezco un ajuste", "mis hijos ya no caben en el cuarto"],
        ["profe llevo años en el fútbol", "sé cuándo pedir", "y este es el momento"],
    ], [
        _o("PROMETER AUMENTO", [('moral', 'j', 7), ('promesa', 'j', {'tipo': 'aumento', 'jornadas': 8, 'falla': -12})],
           "lo hablo con la directiva y le mejoramos", ["confío en usted", "no me falle"],
           "{j} tendrá mejor sueldo", "El técnico de {club} le prometió a {j} una mejora salarial."),
        _o("NO HAY PLATA", [('moral', 'j', -8), ('confianza', None, 2)], "este año no se puede, lo siento",
           ["así es el fútbol", "lo entiendo a medias"], "Sin aumento para {j}",
           "El técnico de {club} cerró la puerta al aumento que pidió {j}."),
        _o("PARTIDO A PARTIDO", [('forma', 'j', 7.5), ('moral', 'j', -2)], "gáneselo en la cancha y hablamos",
           ["reto aceptado", "mire el próximo partido"], "{j} se juega el aumento",
           "En {club} el sueldo de {j} quedó atado a su rendimiento."),
        _visto([('moral', 'j', -6)], ["el silencio cuesta caro", "me toca pensarlo"], "{j}, molesto por el silencio",
               "El pedido de contrato de {j} quedó sin respuesta."),
    ]),
    _d('chat_curso_dt', 'jugador', _veterano, "quiero ser técnico", [
        ["míster quiero hacer el curso de técnico", "son dos noches a la semana", "cuando cuelgue quiero su puesto jaja"],
        ["me gusta lo que usted hace", "dígame si puedo estudiar", "prometo no copiarle las tácticas"],
        ["profe ya tengo libreta", "me inscribí en el curso", "falta su permiso"],
    ], [
        _o("APOYARLO", [('moral', 'j', 6), ('progreso', 'otros:2', 0.15), ('energia', 'j', -8)], "hágale, y practique con los jóvenes",
           ["gracias colega", "ya empiezo a dar órdenes"], "{j} estudia para técnico",
           "El veterano {j} empezó su curso de entrenador con apoyo de {club}."),
        _o("QUE SE ENFOQUE", [('moral', 'j', -4), ('forma', 'j', 7.5)], "primero juegue, luego dirige",
           ["anotado", "pospuesto"], "{j} deja el curso para luego",
           "El técnico de {club} le pidió a {j} concentrarse en jugar."),
        _visto([('moral', 'j', -3)], ["lo tomo como una clase", "de cómo no contestar"], "El curso de {j}, sin respuesta",
               "El pedido de {j} quedó en el aire."),
    ]),
    _d('chat_capi_multas', 'jugador', _capi, "reglamento de multas", [
        ["míster armé un reglamento", "el que llegue tarde paga la fruta", "lo firmamos todos?"],
        ["le propongo algo", "multas chiquitas para el que incumpla", "la plata va para el asado"],
        ["como capitán digo", "este grupo necesita reglas", "cuente conmigo para cobrar"],
    ], [
        _o("APROBARLO", [('moral', 'plantel', 2), ('moral', 'j', 4), ('confianza', None, 2)], "aprobado, y usted cobra",
           ["a la orden", "ya tengo el frasco"], "{j} estrena las multas",
           "El capitán {j} propuso un reglamento interno y el técnico lo aprobó."),
        _o("SIN MULTAS", [('moral', 'j', -5), ('moral', 'plantel', 1)], "nada de cobrar, confío en cada uno",
           ["como diga", "el frasco queda vacío"], "Se cae el reglamento de {j}",
           "El técnico de {club} descartó el reglamento que armó {j}."),
        _visto([('moral', 'j', -3), ('moral', 'plantel', -1)], ["capitán sin respuesta", "bueno, decido solo"],
               "{j} y un reglamento en el aire", "El reglamento del capitán de {club} quedó en borrador."),
    ]),
    _d('chat_capi_horario', 'jugador', _capi, "cambio de horario", [
        ["míster los muchachos piden entrenar más tarde", "con este sol nos derretimos", "a las 5 de la tarde?"],
        ["hablo por el grupo", "el horario de la mañana no cuadra", "muchos llevan a los hijos al colegio"],
        ["le llevo un pedido del plantel", "entrenar en la tarde", "prometemos rendir el doble"],
    ], [
        _o("CAMBIARLO", [('moral', 'plantel', 2), ('energia', 'plantel', 3), ('confianza', None, -2)], "probemos en la tarde",
           ["¡aplausos!", "llevo bloqueador igual"], "{club} entrena por la tarde",
           "El plantel pidió entrenar en la tarde y el técnico aceptó."),
        _o("SE QUEDA IGUAL", [('moral', 'plantel', -2), ('moral', 'j', -2), ('confianza', None, 2)], "el horario se queda",
           ["se lo digo al grupo", "no van a estar felices"], "{club} mantiene su horario",
           "El técnico de {club} no movió los entrenamientos."),
        _visto([('moral', 'plantel', -2)], ["el grupo preguntó", "no sé qué decirles"], "Horario sin respuesta en {club}",
               "El pedido de horario que llevó {j} quedó sin contestar."),
    ]),
    _d('chat_capi_novato', 'jugador', _capi, "bienvenida al novato", [
        ["míster queremos recibir bien a los nuevos", "el que canta mejor se salva", "nos presta el salón?"],
        ["tradición del grupo", "el nuevo canta de pie en la mesa", "usted se anota?"],
        ["hagamos la bienvenida", "sin abusos, solo canciones", "y el que desafine paga el café"],
    ], [
        _o("CON PERMISO", [('moral', 'plantel', 3), ('energia', 'plantel', -3)], "háganlo, pero sin pasarse",
           ["jamás nos pasamos", "bueno, casi jamás"], "Bienvenida cantada en {club}",
           "El plantel recibió a los nuevos con una noche de canciones."),
        _o("SIN RITUALES", [('moral', 'plantel', -2), ('confianza', None, 2)], "a los nuevos se les saluda y ya",
           ["aburrido pero correcto", "ok"], "{club} frena los rituales",
           "El técnico de {club} prefirió saludos sin ritual para los nuevos."),
        _visto([('moral', 'j', -3)], ["lo tomo como un sí", "ya están ensayando"], "Bienvenida sin permiso en {club}",
               "La bienvenida se preparó sin respuesta del técnico."),
    ]),
    _d('chat_suplente_minutos', 'jugador', _suplente, "quiero jugar", [
        ["míster tengo una pregunta", "estoy en el equipo o de adorno?", "porque el banco me tiene marcado"],
        ["le escribo con respeto", "me cansé de calentar sin entrar", "deme una"],
        ["profe ya me sé el color de las butacas", "quiero pisar la cancha", "no le pido más"],
    ], [
        _o("PROMETER MINUTOS", [('moral', 'j', 8), ('promesa', 'j', {'tipo': 'minutos', 'jornadas': 3, 'falla': -12})],
           "en estas fechas le toca", ["lo anoto en grande", "ya limpio los guayos"],
           "{j} tendrá su oportunidad", "El técnico de {club} le prometió minutos a {j}."),
        _o("A GANÁRSELO", [('moral', 'j', -6), ('progreso', 'j', 0.15)], "el puesto se gana entrenando",
           ["lo voy a ganar", "no me mire si fallo"], "{j}, a sudar por el puesto",
           "El técnico de {club} le exigió más a {j} antes de darle minutos."),
        _visto([('moral', 'j', -8)], ["visto a las 11:04", "gracias por la respuesta"], "{j} se siente ignorado",
               "El reclamo de {j} no tuvo respuesta en {club}."),
    ]),
    _d('chat_suplente_estado', 'jugador', _suplente, "lo que subí", [
        ["míster ya vio lo que subí?", "sentado se ve mejor el partido", "fue con humor, ojo"],
        ["profe me preguntaron en la calle", "subí una foto de la banca", "con corazones, nada más"],
        ["aviso para que no se enoje", "puse que soy el mejor suplente del país", "y creo que lo soy"],
    ], [
        _o("PEDIR BORRARLO", [('moral', 'j', -4), ('confianza', None, 2)], "bórrelo, eso no ayuda",
           ["bueno", "borrado con pena"], "{j} borra su indirecta",
           "El técnico de {club} pidió bajar una publicación de {j}."),
        _o("RESPONDER CON HUMOR", [('moral', 'j', 4), ('moral', 'plantel', 1), ('confianza', None, -2)],
           "la mejor silla también la tiene reservada", ["JAJAJA", "le doy me gusta a eso"],
           "Bromas entre el DT y {j}", "{j} subió una indirecta y el técnico de {club} respondió con otra."),
        _visto([('moral', 'j', -3), ('confianza', None, -2)], ["sin comentarios", "entonces lo dejo fijado"],
               "La indirecta de {j} sigue en pie", "Nadie en {club} dijo nada sobre la publicación de {j}."),
    ], foto='meme'),
    _d('chat_suplente_posicion', 'jugador', _suplente, "probarme en otro puesto", [
        ["míster yo puedo jugar en otro puesto", "arquero no, pero casi todo", "pruébeme"],
        ["le tengo una idea para salir del banco", "entreno de lo que haga falta", "diga dónde"],
        ["profe en el barrio jugaba de todo", "déjeme aprender otro puesto", "usted decide cuál"],
    ], [
        _o("PROBARLO", [('progreso', 'j', 0.3), ('energia', 'j', -8), ('moral', 'j', 4)], "vamos a probarlo en los entrenos",
           ["gracias!", "me pongo lo que sea"], "{j} busca puesto nuevo",
           "{j} empezó a entrenar en otras posiciones para sumar minutos."),
        _o("SU PUESTO", [('moral', 'j', -4), ('forma', 'j', 7.5)], "usted es lo que es, y ahí lo quiero mejor",
           ["ok", "me pongo a tope en lo mío"], "{j} se queda en su puesto",
           "El técnico de {club} no quiso cambiar de posición a {j}."),
        _visto([('moral', 'j', -4)], ["bueno", "sigo calentando el banco"], "{j} sin respuesta del técnico",
               "La propuesta de {j} quedó sin contestar."),
    ]),
    _d('chat_comercial', 'jugador', _figura, "un comercial", [
        ["míster me ofrecieron un comercial de yogur", "pagan bien y es medio día", "sale que me dé permiso?"],
        ["profe me quieren en un aviso", "de champú, no se ría", "me pierdo la mañana del entreno"],
        ["tengo un negocio", "una marca de gaseosa me quiere en valla", "con mi mejor pose"],
    ], [
        _o("PERMITIRLO", [('moral', 'j', 7), ('energia', 'j', -10), ('moral', 'plantel', -1)], "vaya, y sonría bonito",
           ["ya ensayé la sonrisa", "gracias míster"], "{j} graba un comercial",
           "La figura de {club} grabó un comercial en horario de entreno."),
        _o("DESPUÉS DEL PARTIDO", [('moral', 'j', -3), ('forma', 'j', 7.5)], "eso se graba después del partido",
           ["le aviso a la marca", "me van a cobrar"], "{j} aplaza su comercial",
           "El técnico de {club} aplazó el comercial de {j}."),
        _visto([('moral', 'j', -4)], ["me voy con o sin permiso", "bueno, mentira"], "El comercial de {j}, en el aire",
               "El comercial de {j} quedó sin aprobar."),
    ], foto='camiseta'),
    _d('chat_foto_gigante', 'jugador', _figura, "una foto en el estadio", [
        ["míster yo vivo en la portada", "cuándo ponen mi foto grande en el estadio?", "una chiquita, no pido más"],
        ["le hablo claro", "soy el que más camisetas vende", "merezco la pared principal"],
        ["profe se me ocurrió algo", "una estatua mía afuera", "bueno, un póster"],
    ], [
        _o("PEDIRLO AL CLUB", [('moral', 'j', 6), ('dinero', 'plantel', -0.002), ('moral', 'otros:3', -2)],
           "voy a pedir un póster grande", ["eso es lo mío", "salgo de perfil"], "Póster gigante para {j}",
           "{club} autorizó un póster de {j} tras su pedido."),
        _o("PRIMERO GANE ALGO", [('moral', 'j', -4), ('forma', 'j', 7.5)], "cuando ganemos algo, hablamos de pósteres",
           ["me pica el orgullo", "me motivó"], "{j} deberá ganarse el póster",
           "El técnico de {club} condicionó el homenaje a {j} a un título."),
        _visto([('moral', 'j', -3)], ["qué frialdad", "me pongo yo mi póster"], "El ego de {j}, sin respuesta",
               "El ego de {j} quedó sin contestar."),
    ], foto='camiseta'),
    _d('chat_parqueo', 'jugador', _figura, "mi parqueadero", [
        ["míster mi carro no cabe", "me quieren dar el parqueadero del fondo", "yo quiero el de la puerta"],
        ["profe quiero estacionar cerca", "llego corriendo todos los días", "y sudo antes del entreno"],
        ["pregunta importante", "quién asigna los parqueaderos?", "porque me tocó el del árbol que ensucia"],
    ], [
        _o("DARLE EL DE LA PUERTA", [('moral', 'j', 4), ('moral', 'plantel', -2)], "quédese con el de la puerta",
           ["rey", "ya llevo cono propio"], "{j} estrena parqueadero",
           "La figura de {club} se quedó con el mejor puesto de estacionamiento."),
        _o("ORDEN DE LLEGADA", [('moral', 'j', -3), ('moral', 'plantel', 2)], "el primero que llega escoge",
           ["me toca madrugar", "qué injusticia"], "Parqueadero al que madrugue",
           "En {club} el parqueadero queda para el que madrugue."),
        _visto([('moral', 'j', -2)], ["ok, parqueo en la cancha", "es broma"], "{j} sin parqueadero fijo",
               "El pedido de {j} quedó en el limbo."),
    ]),
    _d('chat_lesionado_volver', 'jugador', _lesionado, "quiero volver ya", [
        ["míster ya me siento bien", "me quiero reintegrar antes", "el médico dice que no, yo digo que sí"],
        ["no aguanto más la camilla", "ayer corrí a escondidas", "y no me pasó nada"],
        ["profe déjeme volver", "me estoy volviendo loco en la casa", "hasta aprendí a tejer"],
    ], [
        _o("FRENARLO", [('moral', 'j', -3), ('confianza', None, 2)], "escuche al médico, no hay afán",
           ["ufff", "sigo tejiendo"], "{j} seguirá en recuperación",
           "El técnico de {club} no dejó que {j} forzara su vuelta."),
        _o("ARRIESGAR", [('moral', 'j', 5), ('azar', 0.35, [('lesion', 'j', 2), ('texto', "Recaída: la lesión se alargó.")], [('energia', 'j', 5)])],
           "venga suave y vemos cómo responde", ["no lo voy a defraudar", "casi no me duele"],
           "{j} acelera su regreso", "{j} volvió a entrenar antes de lo previsto en {club}."),
        _visto([('moral', 'j', -3)], ["nadie me contesta", "me voy a la camilla"], "{j} espera respuesta",
               "El lesionado {j} se quedó sin respuesta."),
    ]),
    _d('chat_lesionado_charla', 'jugador', _lesionado, "me aburro en la casa", [
        ["míster me puedo sentar en el banco?", "como apoyo moral", "llevo el agua si quiere"],
        ["profe extraño el vestuario", "déjeme ir a las charlas", "aunque sea de adorno"],
        ["le tengo un pedido", "que me dejen dar la charla antes del partido", "ya la ensayé en el baño"],
    ], [
        _o("AL BANCO", [('moral', 'j', 6), ('moral', 'plantel', 2)], "venga, el grupo lo quiere cerca",
           ["me hizo el día", "llevo bandera"], "{j} acompaña al plantel",
           "El lesionado {j} volvió a estar con sus compañeros."),
        _o("QUE DESCANSE", [('moral', 'j', -3), ('energia', 'j', 5)], "cuídese en casa, no lo quiero caminando",
           ["bueno", "veré por televisión"], "{j} se queda en casa",
           "El técnico de {club} le pidió a {j} reposo total."),
        _visto([('moral', 'j', -4)], ["me ignoran por lesionado", "ya entendí"], "{j}, aislado en su casa",
               "{j} se sintió aparte en plena recuperación."),
    ]),
    _d('chat_comida_pais', 'jugador', _extranjero, "cocinar comida de mi país", [
        ["míster me hace falta mi comida", "puedo cocinar para el grupo?", "de {pais}, les va a picar"],
        ["extraño lo de mi casa", "dejan que arme un almuerzo de {pais}", "yo pongo la olla"],
        ["profe el olor de mi país me hace llorar", "déjeme la cocina un mediodía", "prometo no quemar nada"],
    ], [
        _o("ALMUERZO PARA TODOS", [('moral', 'j', 9), ('moral', 'plantel', 2), ('energia', 'plantel', -3)],
           "la cocina es suya, invite a todos", ["se me aguan los ojos", "preparen agua"],
           "{j} cocina para todos", "El plantel de {club} almorzó comida de {pais} hecha por {j}."),
        _o("SOLO PARA USTED", [('moral', 'j', 2), ('moral', 'plantel', -1)], "cocine, pero con la dieta del club",
           ["con dieta no sabe igual", "gracias igual"], "{j} cocina con dieta",
           "{j} cocinó para él solo y sin salirse de la dieta del club."),
        _visto([('moral', 'j', -5)], ["como arroz solo", "y con nostalgia"], "{j} extraña su tierra",
               "El pedido de {j} quedó sin contestar."),
    ], foto='comida'),
    _d('chat_familia_visita', 'jugador', _extranjero, "viene mi familia", [
        ["míster llega mi familia de {pais}", "quiero recibirlos en el aeropuerto", "cae en horario de entreno"],
        ["mis viejos aterrizan esta semana", "no los veo hace un año", "me deja ir a buscarlos?"],
        ["profe hay visita", "vienen hasta con la abuela", "y yo soy el único que habla el idioma del taxi"],
    ], [
        _o("DEJARLO IR", [('moral', 'j', 10), ('energia', 'j', -8)], "vaya y abrace a su abuela de mi parte",
           ["se lo digo tal cual", "gracias de verdad"], "{j} recibe a su familia",
           "{club} le dio la mañana libre a {j} para recibir a los suyos."),
        _o("MANDAR UN CARRO", [('moral', 'j', 3), ('dinero', 'plantel', -0.001)], "el club manda un carro por ellos",
           ["qué detalle", "mi mamá va a llorar"], "El club recibe a los de {j}",
           "El club envió un carro por la familia de {j}."),
        _visto([('moral', 'j', -6)], ["van solos", "y preguntan por mí"], "La visita de {j}, sin respuesta",
               "Nadie contestó el pedido de {j}."),
    ], foto='avion'),
    _d('chat_rep_aumento', 'rep', _figura, "hay que ajustar el sueldo", [
        ["estimado, represento a {j}", "no es por molestar", "pero el mercado lo valora más"],
        ["saludos míster", "mi cliente {j} está feliz", "estaría aún más feliz con un aumento"],
        ["le escribo en nombre de {j}", "llegó una oferta por ahí", "de la que no le digo nada... por ahora"],
    ], [
        _o("ABRIR LA PUERTA", [('moral', 'j', 6), ('promesa', 'j', {'tipo': 'aumento', 'jornadas': 7, 'falla': -12})],
           "conversamos y se lo mejoramos", ["excelente", "esperamos con entusiasmo"],
           "Se abre el contrato de {j}", "El técnico de {club} prometió estudiar una mejora para {j}."),
        _o("DECIRLE QUE NO", [('moral', 'j', -7), ('confianza', None, 3)], "el club tiene su escala y se respeta",
           ["tomamos nota", "tendrá noticias"], "Sin aumento para {j}",
           "El técnico de {club} rechazó el aumento que pedía el agente de {j}."),
        _o("HABLE CON LA DIRECTIVA", [('moral', 'j', -2)], "eso lo ve la directiva, no yo",
           ["qué educado", "iremos con ellos"], "El caso {j} va a la directiva",
           "El técnico de {club} derivó el pedido del agente de {j}."),
        _visto([('moral', 'j', -5)], ["no nos gusta el silencio", "a mi cliente tampoco"], "El agente de {j}, ignorado",
               "El representante de {j} esperó sin respuesta."),
    ]),
    _d('chat_rep_oferta', 'rep', _jug(lambda j: j.personalidad in ('mercenario', 'polemico')), "me están llamando", [
        ["míster rapidito", "hay un club que pregunta por {j}", "usted qué opina?"],
        ["le cuento en confianza", "a {j} lo quieren fuera", "a menos que aquí lo hagan sentir importante"],
        ["puede que {j} reciba ofertas", "prefiero avisarle", "antes de que lo lea en la prensa"],
    ], [
        _o("ES INTOCABLE", [('moral', 'j', 7), ('confianza', None, -2)], "de aquí no sale nadie, es clave",
           ["eso quería oír", "lo tranquilizo"], "{j}, declarado intocable",
           "El técnico de {club} cerró la puerta a la salida de {j}."),
        _o("QUE LLEGUE LA OFERTA", [('moral', 'j', -5), ('forma', 'j', 6.0), ('confianza', None, 2)],
           "si llega algo serio, la escuchamos", ["lo apunto", "anda distraído el muchacho"],
           "Se escuchan ofertas por {j}", "En {club} no descartan vender a {j} si hay una buena propuesta."),
        _visto([('moral', 'j', -4)], ["interpretamos su silencio", "y no nos gusta"], "Rumores alrededor de {j}",
               "El agente de {j} avisó y el técnico de {club} no respondió."),
    ]),
    _d('chat_utilero_lavadora', 'utilero', _jug(), "murió la lavadora", [
        ["míster se murió la lavadora", "hizo un ruido como de tractor", "tengo 40 camisetas sucias"],
        ["profe tengo un problema", "la lavadora echó humo", "y las medias huelen a derrota"],
        ["le cuento y no se enoje", "metí todo junto y ahora hay uniformes rosados", "menos uno"],
    ], [
        _o("COMPRAR OTRA", [('dinero', 'plantel', -0.003), ('moral', 'plantel', 2)], "compre una nueva, y que sea grande",
           ["dios lo bendiga", "le pongo su nombre"], "{club} estrena lavadora",
           "El club compró una lavadora nueva para la utilería."),
        _o("A MANO", [('energia', 'plantel', -2), ('moral', 'plantel', -2), ('confianza', None, 2)],
           "a mano esta semana, ahorremos", ["me van a crecer los brazos", "pobre de mí"], "Lavado a mano en {club}",
           "La utilería de {club} lava los uniformes a mano."),
        _visto([('moral', 'plantel', -2)], ["lavo en el río", "que conste"], "Uniformes sucios en {club}",
               "El utilero avisó del problema y nadie contestó."),
    ], foto='camiseta'),
    _d('chat_utilero_gato', 'utilero', _jug(), "adoptamos un gato", [
        ["míster apareció un gato", "en la lavandería", "ya tiene nombre, se llama Corner"],
        ["profe encontré un gatico entre las medias", "no lo puedo echar", "lo puedo quedar?"],
        ["tengo que confesarle algo", "hace una semana alimento un gato", "y duerme en su silla"],
    ], [
        _o("ADOPTARLO", [('moral', 'plantel', 3), ('confianza', None, -2)], "se queda, y que no se coma los cordones",
           ["usted es buena persona", "Corner le agradece"], "{club} adopta un gato",
           "La nueva mascota de la utilería de {club} se llama Corner."),
        _o("BUSCARLE CASA", [('moral', 'plantel', -2), ('confianza', None, 2)], "busquen quién lo adopte",
           ["se me parte el alma", "ya preguntaré"], "El gato de {club} busca hogar",
           "El técnico de {club} pidió buscarle casa al gato del vestuario."),
        _visto([('moral', 'plantel', -1)], ["el silencio otorga", "se queda"], "Un gato sin permiso en {club}",
               "El utilero no esperó más y dejó al gato en el club."),
    ], foto='perro'),
    _d('chat_pres_gira', 'presidente', _figura, "una sesión de fotos", [
        ["míster tengo una idea", "fotos del plantel con el patrocinador", "mañana temprano"],
        ["necesito al equipo para unas fotos", "con el camión del patrocinador", "es por el bien de todos"],
        ["la marca quiere al plantel sonriendo", "una mañana entera", "no me diga que no"],
    ], [
        _o("IR TODOS", [('confianza', None, 5), ('energia', 'plantel', -6)], "allí estaremos, peinados",
           ["eso es un equipo", "bien peinados"], "{club} posa para su patrocinador",
           "El plantel completo cumplió con la sesión de fotos."),
        _o("SOLO LA FIGURA", [('confianza', None, 1), ('energia', 'j', -8), ('moral', 'j', -2)], "va solo {j}, los demás entrenan",
           ["me sirve", "que vaya de gala"], "{j} va por todos a las fotos",
           "Solo {j} asistió a la sesión de fotos del patrocinador."),
        _visto([('confianza', None, -5)], ["ni una palabra", "lo anoto"], "El presidente, sin respuesta",
               "El técnico de {club} no contestó al presidente."),
    ]),
    _d('chat_pres_once', 'presidente', _figura, "el once del domingo", [
        ["míster no me meto nunca", "pero la gente quiere ver a {j}", "usted ya sabe"],
        ["un hincha me paró en la panadería", "dice que {j} no puede faltar", "piénselo"],
        ["le hablo como hincha", "quiero a {j} en la cancha", "no como presidente, ojo"],
    ], [
        _o("DARLE LA RAZÓN", [('confianza', None, 5), ('moral', 'j', 4)], "tiene razón, va de titular si está bien",
           ["sabía que coincidíamos", "gracias"], "DT y presidente, de acuerdo",
           "El técnico de {club} coincidió con el presidente sobre {j}."),
        _o("DEFENDER EL ONCE", [('confianza', None, -4), ('moral', 'plantel', 3)], "las alineaciones las armo yo",
           ["tiene carácter", "ojalá gane"], "El DT no cede en la alineación",
           "El técnico de {club} dejó claro que la alineación es suya."),
        _visto([('confianza', None, -5)], ["los silencios también opinan", "veremos"], "Silencio ante el presidente",
               "El consejo del presidente de {club} quedó sin respuesta."),
    ]),
    _d('chat_hincha_camiseta', 'hincha', _figura, "una camiseta firmada", [
        ["míster tengo su número porque soy rebelde", "y su camiseta", "me firma una?"],
        ["hola, soy hincha de toda la vida", "mi hijo cumple años", "una camiseta de {j} sería un sueño"],
        ["no me pregunte cómo conseguí su número", "quiero una camiseta de {j}", "le prometo no volver a escribir"],
    ], [
        _o("MANDAR LA CAMISETA", [('confianza', None, 3), ('dinero', 'plantel', -0.001)], "se la mando firmada",
           ["NO LO CREO", "es usted lo máximo"], "Camiseta firmada a un hincha",
           "Un hincha recibió una camiseta de {j} firmada."),
        _o("PEDIR RESPETO", [('confianza', None, -2), ('moral', 'plantel', 1)], "por favor no me escriba a este número",
           ["uy, perdón", "igual lo queremos"], "Un hincha se pasó con el DT",
           "El técnico de {club} pidió respeto a su privacidad."),
        _visto([('confianza', None, -2)], ["ni un autógrafo", "ni modo"], "Hincha sin respuesta",
               "Un hincha de {club} esperó en vano."),
    ], foto='camiseta'),
    _d('chat_hincha_tactica', 'hincha', _figura, "la alineación ideal", [
        ["míster con todo respeto", "ponga cinco delanteros", "es obvio"],
        ["soy de la tribuna norte", "le mandé mi once ideal", "en un papel de panadería"],
        ["le tengo la solución", "arquero adelantado y todos arriba", "yo lo vi en un video"],
    ], [
        _o("DAR LAS GRACIAS", [('confianza', None, 2), ('moral', 'plantel', 1)], "gracias, lo voy a mirar",
           ["me miró!", "ya les conté a todos"], "El DT escucha a la hinchada",
           "El técnico de {club} agradeció las ideas de un hincha."),
        _o("DARLE UNA LECCIÓN", [('confianza', None, -2), ('moral', 'plantel', 2)], "venga al entrenamiento y dirija usted",
           ["jaja no me comprometo", "me retiro a mi sofá"], "El DT y un hincha, cruzados",
           "El plantel de {club} se divirtió con la invitación del técnico a un hincha."),
        _visto([('confianza', None, -2)], ["me dejó en visto un grande", "lo cuento igual"], "La idea de un hincha, en visto",
               "La propuesta de un hincha de {club} quedó sin respuesta."),
    ]),
    _d('chat_mama_comida', 'mama', _joven, "les llevo comida", [
        ["buenas señor técnico", "soy la mamá de {j}", "quiero llevarle lentejas a todos"],
        ["perdone la molestia", "mi niño come mal", "les puedo mandar comida al entreno?"],
        ["señor, preparé una olla", "para el equipo entero", "dígame que sí, ya está hecha"],
    ], [
        _o("ACEPTARLA", [('moral', 'j', 4), ('moral', 'plantel', 2), ('energia', 'plantel', -3)], "que venga, la esperamos",
           ["qué alegría", "llevo cucharas"], "Almuerzo casero en {club}",
           "La mamá de {j} alimentó al plantel."),
        _o("POR AHORA NO", [('moral', 'j', -2), ('confianza', None, 2)], "gracias señora, hay nutricionista",
           ["bueno, la guardo", "que coma bien el niño"], "{club} cuida la dieta",
           "El técnico de {club} declinó la olla de la mamá de {j}."),
        _visto([('moral', 'j', -3)], ["me quedé esperando", "ya se enfrió"], "La olla de la mamá, sin respuesta",
               "La mamá de {j} no recibió contestación."),
    ], foto='comida'),
    _d('chat_mama_sueno', 'mama', _joven, "mi hijo no duerme", [
        ["señor técnico le escribo preocupada", "{j} se la pasa de noche con el celular", "usted lo regaña?"],
        ["no le diga que le escribí", "{j} duerme con los guayos puestos", "y habla de fútbol en sueños"],
        ["buenas noches", "mi hijo sigue despierto", "dígale algo porque a mí no me hace caso"],
    ], [
        _o("HABLAR CON ÉL", [('energia', 'j', 12), ('moral', 'j', -3)], "lo hablo con él sin decir que fue usted",
           ["dios se lo pague", "guarde el secreto"], "{j} tendrá hora de dormir",
           "El técnico de {club} le pidió a {j} dormir mejor."),
        _o("NO METERSE", [('moral', 'j', 2), ('energia', 'j', -8)], "eso es asunto de su casa, señora",
           ["ya veo", "yo le apago el wifi"], "{j} sigue trasnochando",
           "En {club} no se meten con los horarios de casa de {j}."),
        _visto([('energia', 'j', -5)], ["le mando la factura de la luz", "es broma"], "La mamá de {j}, sin respuesta",
               "El aviso sobre {j} quedó sin contestar."),
    ]),
    _d('chat_familia_entradas', 'familia', _capi, "entradas para tu tía", [
        ["mijo necesito entradas", "viene la tía", "y quiere sentarse donde se vea bien"],
        ["hijo te recuerdo que soy tu mamá", "necesito cuatro entradas", "no acepto un no"],
        ["mira que la vecina quiere verte", "consígueme dos", "y no le digas a nadie que te regaño"],
    ], [
        _o("CONSEGUIRLAS", [('dinero', 'plantel', -0.001), ('confianza', None, -2), ('moral', 'plantel', 2)],
           "ya las pido, mamá", ["así me gusta", "y ponte abrigo"], "Entradas para la familia del DT",
           "El técnico de {club} pidió entradas para su familia."),
        _o("SIN FAVORES", [('confianza', None, 3), ('moral', 'plantel', -2)], "mamá, este año no puedo",
           ["qué desagradecido", "igual te quiero"], "El DT no reparte favores",
           "El técnico de {club} no pidió entradas para los suyos."),
        _visto([('confianza', None, -1), ('moral', 'plantel', -1)], ["te voy a llamar", "contesta"], "La mamá del DT, sin respuesta",
               "El técnico de {club} no contestó a su madre."),
    ]),
    _d('chat_dt_consejo', 'dt', _capi, "intercambio de ideas", [
        ["colega, una pregunta de oficio", "cómo aguantan sus muchachos los viajes?", "yo les mando a dormir"],
        ["compa le invito un tinto", "y comparamos entrenos", "sin que se entere la directiva"],
        ["usted que sabe", "me pasa su rutina de calentamiento?", "le paso la mía a cambio"],
    ], [
        _o("COMPARTIR", [('confianza', None, -2), ('progreso', 'otros:3', 0.15), ('energia', 'plantel', 2)],
           "va, le paso el calentamiento y usted el suyo", ["trato hecho", "el tinto lo pongo yo"],
           "Dos técnicos cambian secretos", "El técnico de {club} compartió rutinas con un colega."),
        _o("SECRETOS", [('confianza', None, 2), ('moral', 'plantel', -1)], "mis secretos se quedan en casa",
           ["lo respeto", "pero me deja con la duda"], "El DT guarda sus secretos",
           "El técnico de {club} no compartió sus métodos."),
        _visto([('confianza', None, -2)], ["visto, colega", "esas cosas no se hacen"], "Un colega, en visto",
               "Un técnico rival esperó una respuesta del de {club}."),
    ]),
    _d('chat_dt_pica', 'dt', _capi, "pica antes del partido", [
        ["vaya preparando el pañuelo", "nos vemos pronto", "les vamos a pintar la cara"],
        ["dígale a los suyos que entrenen mucho", "porque contra {rival} no les va a alcanzar", "sin rencores jaja"],
        ["me dijeron que están flojos", "era broma", "o no tanto"],
    ], [
        _o("DEVOLVER LA PICA", [('moral', 'plantel', 4), ('confianza', None, -2)], "lleven babero, que la goleada salpica",
           ["JA", "ya nos vemos en la cancha"], "Cruce de picas entre técnicos",
           "El técnico de {club} respondió a la provocación de un colega."),
        _o("ELEGANCIA", [('moral', 'plantel', 1), ('confianza', None, 2)], "que gane el que juegue mejor",
           ["qué serio", "me aburre ser así"], "El DT contesta con elegancia",
           "El técnico de {club} evitó la pelea con un colega."),
        _o("ENSEÑARSELO AL GRUPO", [('moral', 'plantel', 3), ('energia', 'plantel', -4)], "ya se lo mostré a los muchachos",
           ["eso es juego sucio", "bueno, también vale"], "El vestuario lee la provocación",
           "El vestuario de {club} entrenó con la provocación en la cabeza."),
        _visto([('moral', 'plantel', -2)], ["lo dejo sin habla", "fácil"], "La provocación, sin respuesta",
               "El técnico de {club} no contestó a la provocación."),
    ]),
    _d('chat_mascota_entreno', 'jugador', _joven, "traje mi loro", [
        ["míster no se enoje", "traje a mi loro al entreno", "dice los nombres de todos"],
        ["profe mi loro se quedó solo y me lo traje", "se llama Pelota", "ya aprendió a pitar"],
        ["tengo un visitante en el casillero", "es un loro con pito propio", "me lo dejan?"],
    ], [
        _o("QUE SE QUEDE HOY", [('moral', 'j', 4), ('moral', 'plantel', 3), ('confianza', None, -2)], "hoy sí, que no pite",
           ["no promete", "bueno, pita suave"], "{j} entrena con su loro",
           "{j} llevó su loro y el entrenamiento se llenó de pitazos."),
        _o("A LA CASA", [('moral', 'j', -3), ('confianza', None, 2)], "llévelo a la casa ahora",
           ["me va a odiar", "ya salimos"], "El loro de {j} vuelve a casa",
           "El técnico de {club} no dejó entrar al loro de {j}."),
        _visto([('moral', 'j', -2), ('confianza', None, -1)], ["si no contesta se queda", "ya se quedó"],
               "El loro de {j} se instaló", "Nadie le dijo que no y el loro sigue en {club}."),
    ]),
    _d('chat_primer_sueldo', 'jugador', _joven, "me llegó el primer sueldo", [
        ["míster llegó mi primer sueldo!!", "quiero invitar pizza a todos", "me deja?"],
        ["profe tengo plata por primera vez", "no sé qué hacer", "le invito empanadas al grupo"],
        ["ya cobré", "mi mamá dice que ahorre", "yo digo pizza para los muchachos"],
    ], [
        _o("QUE INVITE", [('moral', 'plantel', 2), ('moral', 'j', 4), ('energia', 'plantel', -3)], "invite, pero que sea después del entreno",
           ["me alcanza para porciones chiquitas", "gracias!"], "{j} invita con su sueldo", "{j} celebró su primer sueldo invitando al plantel de {club}."),
        _o("QUE AHORRE", [('moral', 'j', -2), ('confianza', None, 2)], "guarde esa plata, le va a hacer falta",
           ["habla como mi mamá", "bueno, ahorro"], "{j} guarda su primer sueldo", "El técnico de {club} le aconsejó a {j} ahorrar su primer sueldo."),
        _visto([('moral', 'j', -2)], ["sin respuesta igual compro pizza", "ustedes se lo pierden"], "{j} sin respuesta",
               "{j} invitó a la pizza sin esperar la respuesta del técnico."),
    ], foto='comida'),
    _d('chat_playa', 'jugador', _jug(lambda j: int(j.edad) <= 29), "salida a la playa", [
        ["míster tengo una idea", "paseo de integración el día libre", "con balón en la arena"],
        ["profe nos vamos a la playa varios", "usted viene?", "lleva la gorra"],
        ["organizamos un paseo", "fútbol descalzos y asado", "nos da permiso?"],
    ], [
        _o("APOYARLO", [('moral', 'plantel', 4), ('energia', 'plantel', -5)], "vayan, y usen bloqueador",
           ["usted es lo mejor", "traigo arena para usted"], "Paseo a la playa en {club}",
           "El plantel se fue a la playa tras el pedido de {j}."),
        _o("DÍA LIBRE EN CASA", [('moral', 'plantel', -2), ('energia', 'plantel', 5)], "mejor descansen en casa",
           ["qué fome", "a dormir se ha dicho"], "Sin paseo en {club}",
           "El técnico de {club} prefirió que el plantel descansara."),
        _visto([('moral', 'plantel', -2)], ["ya tenemos bus", "contesten"], "El paseo de {club}, sin permiso",
               "El paseo que armó {j} quedó sin respuesta."),
    ], foto='playa'),
]


# ════════════════════════════════════════════════════════════ contexto de las charlas
def _foto_plantel(estado: dict) -> dict:
    from alpha_football import eventos as E
    return {str(j.id): [int(getattr(j, 'goles', 0) or 0), int(getattr(j, 'lesion_dias', 0) or 0), _nom(j)]
            for j in E._plantel(estado)}


def _ultimo(estado: dict) -> dict:
    """Tu último partido jugado (liga o copa): gf, gc, rival y si fue clásico. {} sin partidos."""
    try:
        from alpha_football import calendario as CAL
        jugados = [x for x in CAL.eventos_user(estado) if x['jugado'] and x.get('gf') is not None]
        if not jugados:
            return {}
        p = jugados[-1]
        from alpha_football.data.clasicos import es_clasico
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        rival = next((x for x in liga.equipos if x.nombre == p['rival']), None)
        return {'gf': int(p['gf']), 'gc': int(p['gc']), 'rival': p['rival'],
                'clasico': bool(rival is not None and es_clasico(mi, rival))}
    except Exception as e:
        logger.error(f"chats: no se pudo leer el último partido: {e}")
        return {}


def _puesto_tabla(estado: dict) -> tuple:
    """(tu puesto, equipos); (0, 0) si la tabla todavía no dice nada."""
    try:
        from alpha_football import eventos as E
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if E._jornada(estado)[1] < E.JORNADAS_MIN_TABLA:
            return 0, 0
        tabla = sorted(liga.equipos, key=lambda x: (-x.puntos, -(x.gf - x.gc), -x.gf))
        return next(i for i, x in enumerate(tabla) if x.id == mi.id) + 1, len(tabla)
    except Exception as e:
        logger.error(f"chats: no se pudo leer la tabla: {e}")
        return 0, 0


def _mencionados(estado: dict, plantel: list) -> tuple:
    """(jugadores que nombraste en la rueda de la jornada, si tu última rueda fue elogiosa)."""
    try:
        from alpha_football import noticias as N
        jornada = int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1)
        temp = int(estado.get('temporada', 1) or 1)
        dichos = " ".join(str(n.get('cuerpo', '')) for n in N.lista(estado)
                          if str(n.get('clave', '')).startswith('prensa:') and n.get('temporada') == temp
                          and jornada - int(n.get('jornada', 0) or 0) <= 1)
        tonos = ((estado.get('datos_carrera') or {}).get('prensa') or {}).get('tonos') or []
        elogio = bool(tonos) and 'elogioso' in (tonos[-1] or [])
        return [j for j in plantel if j.apellido and str(j.apellido) in dichos], elogio
    except Exception as e:
        logger.debug(f"chats: no se pudo leer lo dicho en la rueda: {e}")
        return [], False


def contexto(estado: dict) -> dict:
    """Todo lo que miran las condiciones, leído una vez. Vale con partida nueva o vieja (listas vacías)."""
    from alpha_football import eventos as E
    dc = estado.get('datos_carrera') or {}
    chat = dc.get('chat') if isinstance(dc.get('chat'), dict) else {}
    plantel = E._plantel(estado)
    foto = chat.get('foto') if isinstance(chat.get('foto'), dict) else {}
    goles, recuperados = {}, []
    for j in plantel:
        antes = foto.get(str(j.id))
        if not antes or antes[2] != _nom(j):
            continue
        goles[j.id] = int(getattr(j, 'goles', 0) or 0) - int(antes[0])
        if int(antes[1]) > 0 and not int(getattr(j, 'lesion_dias', 0) or 0):
            recuperados.append(j)
    nuevos, idos = [], []
    previo = chat.get('jornada')
    if previo:
        mi = getattr(estado.get('mi_equipo'), 'nombre', '')
        for h in dc.get('historial_pases') or []:
            if h.get('propio') and (int(h.get('temporada', 0)), int(h.get('jornada', 0))) >= tuple(previo):
                if h.get('a') == mi:
                    nuevos.append(h)
                elif h.get('de') == mi:
                    idos.append(h)
    hoy = None
    try:
        hoy = date.fromisoformat(str(C._hoy_iso(estado)))
    except ValueError:
        pass
    mencionados, elogio = _mencionados(estado, plantel)
    puesto, equipos = _puesto_tabla(estado)
    return {'estado': estado, 'plantel': plantel, 'disp': [j for j in plantel if j.disponible],
            'ult': _ultimo(estado), 'res': list(dc.get('ult_res', []) or []), 'puesto': puesto, 'equipos': equipos,
            'goles': goles, 'recuperados': recuperados, 'nuevos': nuevos, 'idos': idos, 'hoy': hoy,
            'mencionados': mencionados, 'elogio': elogio, 'lujo': estado.get('lujo_partido')}


# ── condiciones: devuelven los jugadores que pueden escribirla ([None] si no escribe ni trata de un jugador)
def _si(ok) -> list:
    return [None] if ok else []


def _res(c: dict, signo: int) -> bool:
    u = c['ult']
    return bool(u) and (u['gf'] > u['gc']) - (u['gf'] < u['gc']) == signo


def _margen(c: dict, n: int) -> bool:
    u = c['ult']
    return bool(u) and (u['gf'] - u['gc'] >= n if n > 0 else u['gf'] - u['gc'] <= n)


def _jugaron(c: dict) -> list:
    return [j for j in c['disp'] if not int(getattr(j, 'jornadas_sin_jugar', 0) or 0)] if c['ult'] else []


def _sin_jugar(c: dict) -> list:
    return [j for j in c['disp'] if int(getattr(j, 'jornadas_sin_jugar', 0) or 0) >= 3]


def _doblete(c: dict) -> list:
    return [j for j in c['plantel'] if c['goles'].get(j.id, 0) >= 2]


def _goleador(c: dict) -> list:
    return [j for j in c['plantel'] if c['goles'].get(j.id, 0) == 1]


def _del_puesto(c: dict) -> list:
    """Los que juegan en la posición del último refuerzo (sin contar al refuerzo)."""
    nombres = {h.get('jugador') for h in c['nuevos']}
    puestos = {h.get('posicion') for h in c['nuevos']}
    return [j for j in c['disp'] if j.posicion in puestos and _nom(j) not in nombres]


def _amigos(c: dict) -> list:
    """Quienes se llevaban con el vendido: los de su posición que siguen en el plantel."""
    puestos = {h.get('posicion') for h in c['idos']}
    return [j for j in c['disp'] if j.posicion in puestos]


def _llegado(c: dict) -> list:
    nombres = {h.get('jugador') for h in c['nuevos']}
    return [j for j in c['disp'] if _nom(j) in nombres]


def _fin_de_anio(c: dict) -> bool:
    h = c['hoy']
    return bool(h) and ((h.month == 12 and h.day >= 15) or (h.month == 1 and h.day <= 10))


def _moral_baja(c: dict) -> list:
    return [j for j in c['disp'] if int(j.moral) < 45]


def _en_forma(c: dict) -> list:
    from alpha_football import forma as FO
    return [j for j in c['disp'] if FO.nivel(j) in ('buena', 'imparable')]


def _del_lujo(c: dict, tema: str) -> list:
    """El tuyo que hizo (o falló) los lujos del último partido (fantasia.tras_partido)."""
    x = c.get('lujo') or {}
    return [j for j in c['disp'] if x.get('mio') and x.get('tema') == tema and j.id == x.get('id')]


def _capitan_c(c: dict) -> list:
    cap = capitan.de(c['estado'].get('mi_equipo')) if c['estado'].get('mi_equipo') is not None else None
    return [cap] if cap is not None and cap in c['disp'] else []


def _ch(ident: str, quien: str, cond, tema: str, formas: list, opciones: list, peso: int = 4, foto: str = '') -> dict:
    return {'id': ident, 'quien': quien, 'cond': cond, 'tema': tema, 'formas': formas, 'opciones': opciones,
            'peso': peso, 'defecto': len(opciones) - 1, 'foto': foto}


def _r(digo: str, contesta: list, efectos: list, texto: str, titular: str = '', noticia: str = '') -> dict:
    return _o(texto, efectos, digo, contesta, titular, noticia)


def _m(v: int) -> list:
    return [('moral', 'j', v)]


def _p(v: int) -> list:
    return [('moral', 'otros:2', v)]


def _k(v: int) -> list:
    return _p(v)


# ════════════════════════════════════════════════════════════ 30 charlas sueltas
CHARLAS: list = [
    _ch('ch_victoria', 'jugador', lambda c: _jugaron(c) if _res(c, 1) else [], "ganamos", [
        ["ganamos míster!!", "todavía me tiemblan las piernas", "qué partidazo"],
        ["profe qué noche", "ya me puedo dormir tranquilo"],
    ], [_r("muy bien, así se juega", ["gracias!", "vamos por más"], _m(2), "FELICITAR"),
        _r("ganamos, pero faltó definición", ["siempre falta algo jaja"], _m(-2), "EXIGIR MÁS")]),
    _ch('ch_derrota', 'jugador', lambda c: _jugaron(c) if _res(c, -1) else [], "perdimos", [
        ["míster qué rabia", "no me entra una", "me tiro al sofá y no hablo con nadie"],
        ["perdón por hoy", "me comí el error", "no va a volver a pasar"],
    ], [_r("cabeza arriba, vamos juntos", ["gracias míster", "eso me hacía falta"], _m(3), "ANIMAR"),
        _r("hay que corregir eso ya", ["sí señor", "mañana me quedo"], _m(-1), "EXIGIR")]),
    _ch('ch_goleada_favor', 'utilero', lambda c: _si(_margen(c, 3)), "esa goleada", [
        ["míster qué goleada", "se me quemó el arroz de la emoción"],
        ["las camisetas llegaron sudadas de alegría", "lavo con gusto"],
    ], [_r("el grupo se lo merecía", ["y yo que lloré en la esquina"], _p(1), "CELEBRAR", "El utilero celebra la goleada",
           "Hasta la utilería de {club} festejó la goleada."),
        _r("guarde la emoción, falta mucho", ["bueno, bueno", "guardada"], _p(-1), "CALMAR")]),
    _ch('ch_goleada_contra', 'hincha', lambda c: _si(_margen(c, -3)), "qué pasó hoy", [
        ["míster qué fue eso", "apagué el televisor a los 60", "dígame que hay plan"],
        ["con respeto, qué papelón", "mi suegro no me habla"],
    ], [_r("vamos a levantarnos", ["eso espero", "aquí seguimos"], _k(2), "PROMETER REACCIÓN"),
        _r("es un mal día, nada más", ["ojalá"], _k(-1), "RESTARLE")]),
    _ch('ch_clasico_ganado', 'presidente', lambda c: _si(c['ult'].get('clasico') and _res(c, 1)), "el clásico es nuestro", [
        ["míster qué fecha", "en la oficina me aplauden a mí", "como si yo hubiera jugado"],
        ["ganar a {rival} no tiene precio", "bueno, sí tiene, pero se lo debo"],
    ], [_r("es de todo el grupo", ["bien dicho", "me gusta"], _p(2), "COMPARTIRLO"),
        _r("ahora a pensar en lo que sigue", ["serio usted", "me parece"], _k(1), "PASAR PÁGINA")]),
    _ch('ch_clasico_perdido', 'jugador', lambda c: _jugaron(c) if c['ult'].get('clasico') and _res(c, -1) else [], "el clásico", [
        ["no quiero salir a la calle", "me tienen loco los amigos del otro equipo"],
        ["ese partido no se puede perder así", "me dolió en el alma"],
    ], [_r("el próximo es nuestro", ["lo juro", "ya lo marqué en el calendario"], _m(3), "DAR FE"),
        _r("no se hunda por un partido", ["fácil decirlo", "pero gracias"], _m(-1), "BAJAR DRAMA")]),
    _ch('ch_racha_buena', 'jugador', lambda c: _jugaron(c) if c['res'][-2:] == ['G', 'G'] else [], "racha", [
        ["míster esto huele a campeones", "ya no nos gana nadie jaja"],
        ["qué racha", "hasta el bus va más contento"],
    ], [_r("disfrútenlo sin soltar", ["cero confianzas, prometido"], _m(2), "DISFRUTAR"),
        _r("nada de sacar pecho todavía", ["uy", "bueno, bajito el pecho"], _m(-1), "FRENAR")]),
    _ch('ch_sin_ganar', 'hincha', lambda c: _si(len(c['res']) >= 3 and 'G' not in c['res'][-3:]), "sin ganar", [
        ["míster llevamos rato sin alegrías", "yo sigo yendo igual"],
        ["aquí el barrio está preocupado", "ponga a alguien que meta goles"],
    ], [_r("no vamos a bajar los brazos", ["eso quería leer", "le creo"], _k(2), "DAR LA CARA"),
        _r("confíen en el proceso", ["el proceso ya me tiene cansado jaja"], _k(-1), "PEDIR CALMA")]),
    _ch('ch_doblete', 'jugador', _doblete, "dos goles míos", [
        ["míster vio?", "dos goles míos esta semana", "hoy no me aguanta nadie"],
        ["profe marqué dos", "guarde la camisilla para el museo"],
    ], [_r("enorme, siga así", ["con esa felicitación marco tres"], _m(3), "FELICITAR", "{j}, en racha goleadora",
           "{j} celebró sus dos goles de la semana en {club}."),
        _r("bien, ahora dé asistencias", ["justo cuando iba a disfrutar", "va"], _m(-2), "PEDIR MÁS")], peso=12),
    _ch('ch_gol', 'jugador', _goleador, "mi gol", [
        ["profe mi gol de la semana", "lo vi veinte veces", "no me canso"],
        ["metí uno", "se lo dedico al que lava los guayos"],
    ], [_r("golazo, bien hecho", ["gracias míster!"], _m(2), "APLAUDIR"),
        _r("bonito, pero mire el marcaje", ["siempre mirando lo feo jaja"], _m(-1), "CORREGIR")], peso=8),
    _ch('ch_sin_jugar', 'jugador', _sin_jugar, "llevo rato sin jugar", [
        ["míster yo sigo aquí", "por si me había olvidado"],
        ["llevo semanas en el banco", "ya no siento las piernas de tanto estar sentado"],
    ], [_r("téngame paciencia, le toca", ["ojalá pronto", "gracias"], _m(3), "DARLE ESPERANZA"),
        _r("siga entrenando fuerte", ["si eso es todo lo que hay...", "va"], _m(-2), "SEGUIR IGUAL")], peso=8),
    _ch('ch_regreso', 'jugador', lambda c: c['recuperados'], "ya estoy de vuelta", [
        ["míster tengo alta", "me siento como nuevo", "bueno, casi"],
        ["profe ya corro", "no lo puedo creer", "aquí estoy para lo que necesite"],
    ], [_r("bienvenido, vamos con calma", ["lo que usted diga", "gracias por esperar"], _m(3), "RECIBIRLO", "{j} vuelve tras la lesión",
           "{j} recibió el alta y volvió al trabajo en {club}."),
        _r("se gana el puesto entrenando", ["obvio", "ahí estaré"], _m(-1), "EXIGIR")], peso=14),
    _ch('ch_refuerzo', 'jugador', _del_puesto, "llegó alguien a mi puesto", [
        ["míster ya vi el refuerzo", "juega donde juego yo", "me está diciendo algo?"],
        ["felicitaciones por el fichaje", "me va a tocar sudar doble"],
    ], [_r("la competencia lo hace mejor", ["vale, que venga", "no me gana fácil"], _m(2), "MOTIVARLO"),
        _r("el que mejor esté, juega", ["anotado", "qué frío jaja"], _m(-2), "SIN PROMESAS")], peso=14),
    _ch('ch_llegado', 'jugador', _llegado, "recién llegado", [
        ["míster gracias por traerme", "ya me aprendí dos nombres", "me faltan veinte"],
        ["profe vengo con todo", "dónde queda el baño?"],
    ], [_r("bienvenido, pida lo que necesite", ["qué bien me recibieron"], _m(3), "ACOGER"),
        _r("rápido a entrenar", ["ya voy corriendo"], _m(-1), "AL GRANO")], peso=14),
    _ch('ch_vendido', 'jugador', _amigos, "se fue un compañero", [
        ["míster me va a hacer falta", "jugábamos play todas las noches", "así es esto"],
        ["se fue un parcero", "nadie me va a pasar la sal igual"],
    ], [_r("lo entiendo, aquí tiene al grupo", ["gracias", "me quedo con eso"], _m(2), "ACOMPAÑAR"),
        _r("es el fútbol, a lo que sigue", ["sí, supongo"], _m(-3), "PASAR PÁGINA")], peso=14),
    _ch('ch_fin_anio', 'familia', lambda c: _si(_fin_de_anio(c)), "feliz año", [
        ["hijo feliz año", "y que ganes, que las vecinas preguntan"],
        ["ya cenaste?", "deja de mirar videos de fútbol y abraza a tu mamá"],
    ], [_r("feliz año, mamá, los quiero", ["ay mijo", "yo también"], _p(1), "ABRAZARLA"),
        _r("estoy estudiando al rival", ["como siempre", "te guardo natilla"], _k(-1), "SEGUIR")], peso=20),
    _ch('ch_puntero', 'presidente', lambda c: _si(c['puesto'] == 1), "somos primeros", [
        ["míster me paro a ver la tabla", "vamos primeros", "la imprimí"],
        ["primeros, primeros, primeros", "disculpe, estoy emocionado"],
    ], [_r("falta mucho, cabeza fría", ["qué aguafiestas", "bien"], _k(2), "ENFRIAR"),
        _r("disfrute, se lo ganó el grupo", ["me abrazo solo"], _p(1), "DISFRUTAR")], peso=8),
    _ch('ch_abajo', 'presidente', lambda c: _si(c['equipos'] >= 8 and c['puesto'] > c['equipos'] - 3), "estamos abajo", [
        ["míster la tabla me quita el sueño", "estamos en la zona de abajo", "qué hacemos"],
        ["le pregunto sin rodeos", "salimos de esta?"],
    ], [_r("salimos, se lo aseguro", ["le creo", "no me falle"], _k(2), "ASEGURARLO"),
        _r("denme apoyo y tiempo", ["el tiempo es lo que no sobra"], _k(-1), "PEDIR APOYO")], peso=10),
    _ch('ch_nombrado', 'jugador', lambda c: [j for j in c['mencionados'] if not c['elogio']], "me nombró en la rueda", [
        ["míster me mandaron el video", "me nombró en la rueda", "todo bien?"],
        ["profe salí en su rueda de prensa", "mi tía ya me escribió"],
    ], [_r("fue para cuidarlo, tranquilo", ["bueno, me quedo tranquilo"], _m(2), "ACLARAR"),
        _r("no lea tanto las noticias", ["es difícil", "pero va"], _m(-1), "RESTARLE")], peso=12),
    _ch('ch_elogiado', 'jugador', lambda c: [j for j in c['mencionados'] if c['elogio']], "me elogió en la rueda", [
        ["míster vi sus palabras", "me emocioné, se lo digo", "gracias"],
        ["qué cosas dijo de mí", "mi mamá lo tiene en repetición"],
    ], [_r("se lo merece, siga", ["me motiva muchísimo"], _m(2), "RATIFICARLO"),
        _r("no se suba a la nube", ["ya bajo, ya bajo"], _m(-1), "BAJARLE")], peso=14),
    _ch('ch_moral_baja', 'jugador', _moral_baja, "no ando bien", [
        ["míster no ando con ganas", "ni el café me sube el ánimo"],
        ["le soy sincero", "estoy raro últimamente", "no sé si es el fútbol o qué"],
    ], [_r("cuénteme, aquí estoy", ["gracias por preguntar", "ya me siento mejor"], _m(3), "ESCUCHAR"),
        _r("se le pasa entrenando", ["ojalá", "ya veremos"], _m(-2), "RESTARLE")], peso=10),
    _ch('ch_forma', 'jugador', _en_forma, "estoy en mi mejor momento", [
        ["míster me siento volando", "no me quiero ni bajar del balón"],
        ["profe estoy fino", "hasta los pases malos me salen bien"],
    ], [_r("aprovéchelo, lo quiero fino", ["cuente con eso"], _m(2), "ANIMAR"),
        _r("cuide el sueño para sostenerlo", ["a dormir temprano, va"], _m(-1), "CUIDARLO")], peso=8),
    _ch('ch_capi_animo', 'jugador', _capitan_c, "el ánimo del grupo", [
        ["míster cómo ve al grupo?", "yo lo veo con ganas", "pregunto para no dormirnos"],
        ["le reporto como capitán", "todo tranquilo", "casi todo"],
    ], [_r("muy bien, sigan así", ["a la orden"], _m(2), "FELICITAR"),
        _r("quiero más exigencia", ["les aviso, no les va a gustar"], _m(-1), "EXIGIR")]),
    _ch('ch_utilero_medias', 'utilero', lambda c: _si(bool(c['ult'])), "las medias", [
        ["míster me faltan 12 medias", "siempre las de la izquierda"],
        ["se llevan las toallas", "tengo nombres pero no le digo"],
    ], [_r("pida nuevas y que firmen al recibir", ["así se organiza esto"], _p(1), "ORGANIZAR"),
        _r("que se las arreglen", ["ay míster", "bueno"], _p(-1), "DEJARLO")], peso=3),
    _ch('ch_mama_dormir', 'familia', lambda c: _si(bool(c['ult'])), "cómo estás", [
        ["mijo cómo estás", "te vi en la tele con cara de trasnocho"],
        ["ya comiste?", "no me digas que solo café"],
    ], [_r("bien mamá, ya como", ["eso me gusta"], _p(1), "TRANQUILIZARLA"),
        _r("estoy con el partido en la cabeza", ["lo de siempre", "come algo"], _p(-1), "SER HONESTO")], peso=3),
    _ch('ch_hincha_apoyo', 'hincha', lambda c: _si(c['ult'] and not _margen(c, -3)), "apoyo", [
        ["míster solo quiero decir gracias", "por hacerme gritar los domingos"],
        ["aquí desde la tribuna", "no le fallamos"],
    ], [_r("gracias por estar", ["me hizo el día", "a muerte"], _k(1), "AGRADECER"),
        _r("no me escriba a esta hora", ["uy, perdón", "era con cariño"], _k(-1), "PEDIR ESPACIO")], peso=3),
    _ch('ch_dt_saludo', 'dt', lambda c: _si(bool(c['ult'])), "saludos de colega", [
        ["colega vi su partido", "buen trabajo", "aunque yo hubiera cambiado algo"],
        ["le mando saludos", "a ver si un día tomamos tinto"],
    ], [_r("gracias colega, igualmente", ["un abrazo"], _k(1), "CORDIAL"),
        _r("yo también vi el suyo, uy", ["jaja duro", "nos vemos"], _p(1), "PICAR")], peso=3),
    _ch('ch_entreno_pesado', 'jugador', lambda c: c['disp'] if c['ult'] else [], "el entreno de hoy", [
        ["míster ese circuito casi me mata", "me siento como arroz pegado"],
        ["pregunta inocente", "mañana hay menos trote?"],
    ], [_r("mañana bajamos un poco", ["usted es un santo"], _m(1), "AFLOJAR"),
        _r("mañana hay más", ["sabía", "no vuelvo a preguntar"], _m(-2), "APRETAR")], peso=3),
    _ch('ch_utilero_guayos', 'utilero', lambda c: _si(len(c['disp']) >= 11 and bool(c['ult'])), "el cuarto de guayos", [
        ["míster les dejo los guayos limpios", "y huelen a hierba con cariño"],
        ["hoy brillé botas hasta con la lengua", "bueno, no tanto"],
    ], [_r("gracias, sin usted no hay equipo", ["me va a hacer llorar"], _p(1), "AGRADECER"),
        _r("que quede todo en su sitio", ["sí señor, todo en su sitio"], _p(-1), "ORDENAR")], peso=3),
    _ch('ch_lujo_gol', 'jugador', lambda c: _del_lujo(c, 'gol'), "vio mi gol?", [
        ["míster lo vio??", "dígame que lo vio", "mi primo ya lo tiene de tono"],
        ["profe ese gol lo soñé anoche", "bueno, no, pero queda bien decirlo"],
        ["ya van como mil videos", "en uno me ponen capa jaja"],
    ], [_r("lo vi tres veces, siga animándose", ["jaja solo tres?", "gracias míster"], _m(3), "CELEBRARLO"),
        _r("muy lindo, la próxima tóquela", ["ay míster", "va, la toco", "a veces"], _m(-1) + _k(1), "BAJARLE")], peso=30, foto='pelota'),
    _ch('ch_lujo_baile', 'jugador', lambda c: _del_lujo(c, 'baile'), "me salió todo", [
        ["míster hoy me salía todo", "hasta el que no quería hacer"],
        ["el lateral de ellos me pidió la camiseta", "creo que para quemarla"],
    ], [_r("la gente paga por verlo a usted", ["me va a hacer sonrojar"], _m(3) + _p(1), "ELOGIARLO"),
        _r("cuídese, que lo van a buscar", ["tranquilo, soy rápido", "bueno, me cuido"], _m(-1) + _k(1), "CUIDARLO")], peso=30, foto='botin'),
    _ch('ch_lujo_caro', 'jugador', lambda c: _del_lujo(c, 'caro'), "se me fue la mano", [
        ["míster ya sé", "ya sé", "no me diga nada"],
        ["profe la próxima la toco fácil", "perdón por los adornos"],
    ], [_r("inténtelo siempre, pero lejos de nuestro arco", ["trato hecho", "gracias por no gritar"], _m(3), "RESPALDARLO"),
        _r("menos adorno o va al banco", ["entendido", "duele pero entendido"], _m(-3) + _k(1), "APRETARLO")], peso=30),
    _ch('ch_joven_consejo', 'jugador', lambda c: [j for j in c['disp'] if int(j.edad) <= 20], "un consejo", [
        ["profe una pregunta", "cómo se vence el miedo antes de salir?"],
        ["míster yo quiero ser como usted", "bueno, como los que usted pone"],
    ], [_r("respire y diviértase, eso es todo", ["lo voy a intentar", "gracias"], _m(2), "ENSEÑAR"),
        _r("el miedo se quita entrenando", ["ok, me pongo"], _m(-1), "SER SECO")], peso=5),
]

POR_ID = {ev['id']: ev for ev in DECISIONES + CHARLAS}


# ════════════════════════════════════════════════════════════ responder y cierre
POR_ID['chat_lesionado_volver']['sigue'] = lambda prot: int(getattr(prot[0], 'lesion_dias', 0) or 0) > 0      # ya sanó: no hay nada que forzar


def _protagonistas(estado: dict, evd: dict) -> list:
    from alpha_football import eventos as E
    return E.protagonistas(estado, evd)


def responder(estado: dict, msg: dict, indice: int, rng=None) -> list:
    """Respuesta a una charla suelta: efectos pequeños y noticia solo si la opción la trae."""
    from alpha_football import eventos as E
    evd = msg['evento']
    ev = POR_ID.get(evd.get('id'))
    prot = _protagonistas(estado, evd)
    if ev is None or len(prot) < len(evd.get('protagonistas', [])):
        evd['resuelto'], evd['resumen'] = -1, ["La charla se cerró sola."]
        return evd['resumen']
    indice = max(0, min(int(indice), len(ev['opciones']) - 1))
    op = ev['opciones'][indice]
    lineas = E.aplicar(estado, op['efectos'], prot, rng)
    evd['resuelto'], evd['resumen'] = indice, lineas
    if op.get('titular'):
        E.registrar_noticia(estado, E._fmt(op['titular'], estado, prot) if prot else op['titular'],
                            E._fmt(op['noticia'], estado, prot) if prot else
                            op['noticia'].format(club=getattr(estado.get('mi_equipo'), 'nombre', 'el club')),
                            jugadores=list(evd.get('protagonistas', [])), evento=ev['id'], opcion=indice)
    return lineas


def dejar_en_visto(estado: dict, msg: dict, rng=None) -> None:
    """Charla sin responder: se cierra sola (resuelto = -1), con un efecto mínimo y sin noticia."""
    from alpha_football import eventos as E
    evd = msg['evento']
    prot = _protagonistas(estado, evd)
    contacto = str((msg.get('contacto') or {}).get('clave', ''))
    lineas = E.aplicar(estado, _m(-1), prot, rng) if prot and contacto.startswith('jugador:') else []
    evd['resuelto'], evd['resumen'] = -1, ["Lo dejaste en visto."] + lineas


MAX_CHARLAS_ABIERTAS = 4          # con tantas sin contestar, nadie más te escribe


def cierre_charlas(estado: dict, rng=None, evitar: str = '', forzar: int = None) -> list:
    """Manda de 0 a 2 charlas (nunca dos de la misma persona) y guarda lo que se compara la próxima jornada.
    `evitar`: clave de quien ya te escribió una decisión en este cierre."""
    azar = rng or random.Random()
    if estado.get('liga') is None or estado.get('mi_equipo') is None:
        return []
    dc = estado.setdefault('datos_carrera', {})
    chat = dc.get('chat')
    if not isinstance(chat, dict):
        chat = dc['chat'] = {}
    chat['n'] = int(chat.get('n', 0) or 0) + 1
    vistas = chat.get('vistas')
    if not isinstance(vistas, dict):
        vistas = chat['vistas'] = {}
    ctx = contexto(estado)
    cuantas = forzar if forzar is not None else azar.choices((0, 1, 2), weights=PESOS_CUANTAS)[0]
    cands = []
    for ev in CHARLAS:
        if chat['n'] - int(vistas.get(ev['id'], -999)) < ENFRIAMIENTO_CHARLA:
            continue
        try:
            quienes = ev['cond'](ctx)
        except Exception as e:
            logger.error(f"chats: la condición de {ev['id']} falló: {e}")
            continue
        if quienes:
            cands.append((ev, quienes))
    from alpha_football import correo as C
    abiertos = [m for m in C.bandeja(estado) if (m.get('evento') or {}).get('resuelto', 0) is None]
    cuantas = min(cuantas, max(0, MAX_CHARLAS_ABIERTAS - sum(bool(m['evento'].get('charla')) for m in abiertos)))
    usados, out = {evitar} if evitar else set(), []
    usados |= {(m.get('contacto') or {}).get('clave', '') for m in abiertos}      # quien espera respuesta no insiste
    while cands and len(out) < cuantas:
        k = azar.choices(range(len(cands)), weights=[c[0]['peso'] for c in cands])[0]
        ev, quienes = cands.pop(k)
        prot = azar.choice(quienes)
        prot = [prot] if prot is not None else []
        datos_contacto = _contacto(estado, ev['quien'], prot, azar)
        contacto = datos_contacto[0]['clave']
        if contacto in usados:
            continue
        usados.add(contacto)
        msg = enviar(estado, ev, prot, azar, charla=True, contacto_datos=datos_contacto)
        vistas[ev['id']] = chat['n']
        out.append(msg)
    from alpha_football import eventos as E
    chat['foto'] = _foto_plantel(estado)
    chat['jornada'] = [int(estado.get('temporada', 1) or 1), int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1)]
    return out
