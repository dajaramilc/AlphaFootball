# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Catálogo ampliado de eventos de vestuario (v0.4.30.0)
40 eventos nuevos con el mismo formato que alpha_football.eventos.EVENTOS. No importa `eventos`
arriba (evita importación circular): los ayudantes importan adentro. Se une al catálogo original
en eventos.py, antes de POR_ID.
"""
from __future__ import annotations


def _uno(e, r, filtro=lambda j: True):
    from alpha_football import eventos as E
    return E._uno(e, r, filtro)


def _dos(e, r, f1=lambda j: True, f2=lambda j: True):
    from alpha_football import eventos as E
    return E._dos(e, r, f1, f2)


def _capitan_y_rival(e, r):
    """El capitán de verdad y otro que le discute la cinta: uno de los que más mandan."""
    from alpha_football import capitan as K, eventos as E
    mi = e.get('mi_equipo')
    cap = K.de(mi) if mi is not None else None
    otros = [j for j in K.candidatos(mi, 6) if j is not cap and any(j is x for x in E._disp(e))] if cap is not None else []
    return [cap, r.choice(otros)] if otros else None


def _media(e):
    from alpha_football import eventos as E
    return E._media(e)


def _figura(e, r):
    from alpha_football import eventos as E
    return E._figura(e, r)


def _extranjero(e, r):
    from alpha_football import eventos as E
    return E._extranjero(e, r)


EVENTOS_EXTRA: list = [
    {'id': 'musica_vestuario', 'peso': 6, 'remitente': 'club', 'defecto': 2,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Pelea por la música: {j} quiere cambiar el parlante",
     'cuerpo': "En el vestuario hubo pelea por el parlante: {j} quiere poner sus canciones y el grupo "
               "se puso de mal genio. Nos pide que usted decida.",
     'variantes': [
         ("Pelea por la música: {j} quiere cambiar el parlante",
          "En el vestuario hubo pelea por el parlante: {j} quiere poner sus canciones y el grupo "
          "se puso de mal genio. Nos pide que usted decida."),
         ("El vestuario de {club}, dividido por la música",
          "{j} se adueñó del parlante y a la mitad del plantel no le gustó ni una estrofa. Hubo "
          "gritos, portazos y una lista de canciones borrada. Falta su decisión."),
         ("{j} y el pleito por la música del vestuario",
          "Lo que empezó como una discusión de gustos terminó en pleito: {j} quiere el parlante a su "
          "manera y los demás amenazan con apagarlo. El cuerpo técnico no sabe qué hacer."),
     ],
     'opciones': [
         {'texto': "QUITAR EL PARLANTE", 'efectos': [('moral', 'j', -6), ('moral', 'plantel', 2)],
          'titular': "{club} apaga el parlante del vestuario",
          'noticia': "El club retiró el parlante del vestuario después de la pelea que armó {j} por la "
                     "música. El plantel, por ahora, agradece el silencio."},
         {'texto': "QUE ELIJA ÉL", 'efectos': [('moral', 'j', 6), ('moral', 'otros:3', -4)],
          'titular': "{j} se queda con el parlante",
          'noticia': "El técnico de {club} dejó que {j} maneje la música del vestuario. Más de uno "
                     "escuchó su canción con cara de pocos amigos."},
         {'texto': "SORTEAR EL PARLANTE", 'efectos': [('moral', 'plantel', 3), ('moral', 'j', -2)],
          'titular': "El parlante de {club} se sortea cada semana",
          'noticia': "Para acabar con la pelea, el cuerpo técnico instauró un sorteo para elegir la "
                     "música del vestuario. {j} aceptó, aunque no del todo convencido."},
     ]},
    {'id': 'apodo_molesto', 'peso': 5, 'remitente': 'jugador', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j}: el apodo que me pusieron no gusta",
     'cuerpo': "Míster, en el vestuario me están diciendo de una manera que no me gusta. Ya les pedí "
               "que pararan y siguen. Necesito que usted ponga orden.\n{j}",
     'variantes': [
         ("{j}: el apodo que me pusieron no gusta",
          "Míster, en el vestuario me están diciendo de una manera que no me gusta. Ya les pedí "
          "que pararan y siguen. Necesito que usted ponga orden.\n{j}"),
         ("{j} pide respeto: el apodo pasa de castaño",
          "Míster, yo aguanto bromas, pero el apodo que corre por el vestuario ya me pasa de la "
          "raya. Dígales algo, porque si les contesto yo, el que queda mal soy yo.\n{j}"),
         ("Apodo incómodo: {j} se planta ante el grupo",
          "Míster, hablé con los muchachos por lo del apodo y no me hicieron caso. Si esto sigue, "
          "se va a armar un problema más grande en el vestuario.\n{j}"),
     ],
     'opciones': [
         {'texto': "PROHIBIR EL APODO", 'efectos': [('moral', 'j', 5), ('moral', 'plantel', -2)],
          'titular': "{club} prohíbe los apodos en el vestuario",
          'noticia': "El técnico de {club} cortó de raíz las bromas pesadas con {j} y prohibió los "
                     "apodos dentro del grupo. Algunos compañeros se quedaron con la espina."},
         {'texto': "REÍRSE CON EL GRUPO", 'efectos': [('moral', 'j', -5), ('moral', 'plantel', 3)],
          'titular': "El apodo de {j} sigue sonando en {club}",
          'noticia': "El entrenador le restó importancia a la queja de {j} y el apodo se quedó en el "
                     "vestuario. El grupo se ríe; el jugador, no."},
     ]},
    {'id': 'guayos_suerte', 'peso': 5, 'remitente': 'jugador', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j}: me robaron los guayos de la suerte",
     'cuerpo': "Míster, alguien me sacó los guayos con los que marco siempre. No quiero jugar con "
               "otros, siento que se me va la racha. ¿Qué hacemos?\n{j}",
     'variantes': [
         ("{j}: me robaron los guayos de la suerte",
          "Míster, alguien me sacó los guayos con los que marco siempre. No quiero jugar con "
          "otros, siento que se me va la racha. ¿Qué hacemos?\n{j}"),
         ("Desaparecieron los guayos de {j}",
          "Míster, le cuento antes de que el grupo se entere: me desaparecieron del casillero los "
          "guayos de la suerte. Sin esos, mi pierna izquierda es de madera.\n{j}"),
         ("Sin guayos de la suerte: {j} está preocupado",
          "Míster, alguien se llevó mis guayos de la suerte del vestuario y estoy que no duermo. "
          "Necesito resolver esto antes del partido.\n{j}"),
     ],
     'opciones': [
         {'texto': "COMPRARLE OTROS", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'j', 6), ('forma', 'j', 7.5)],
          'titular': "{club} le compra guayos nuevos a {j}",
          'noticia': "Después del robo de su calzado de la suerte, {club} le compró otros guayos a {j}, "
                     "que dice sentirse renovado."},
         {'texto': "BUSCAR AL CULPABLE", 'efectos': [('azar', 0.5, [('moral', 'j', 4), ('dinero', 'j', 0.01)],
                                                    [('moral', 'j', -6), ('moral', 'plantel', -2)])],
          'titular': "Investigan el robo de los guayos de {j}",
          'noticia': "{club} abrió una pesquisa por los guayos de la suerte de {j}. El asunto tiene al "
                     "vestuario en vilo."},
         {'texto': "JUGAR CON LOS PRESTADOS", 'efectos': [('moral', 'j', -4), ('forma', 'j', 5.0)],
          'titular': "{j} estrena guayos prestados",
          'noticia': "Sin sus guayos de la suerte, {j} jugará con un par prestado. El jugador no lo "
                     "tomó nada bien."},
     ]},
    {'id': 'cabala_rara', 'peso': 5, 'remitente': 'jugador', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} y su cábala nueva",
     'cuerpo': "Míster, le cuento mi cábala: desde ahora entro al camerino con el pie izquierdo y "
               "escucho la misma canción dos veces. Los muchachos dicen que estoy loco.\n{j}",
     'variantes': [
         ("{j} y su cábala nueva",
          "Míster, le cuento mi cábala: desde ahora entro al camerino con el pie izquierdo y "
          "escucho la misma canción dos veces. Los muchachos dicen que estoy loco.\n{j}"),
         ("La cábala de {j} que tiene al grupo extrañado",
          "Míster, adopté una cábala nueva para romper la mala racha: tres vueltas al campo y un "
          "saludo al banderín. El vestuario me mira raro.\n{j}"),
         ("{j} quiere imponer su ritual antes de jugar",
          "Míster, necesito que me deje hacer mi ritual antes de cada partido. Es cosa de mañas, "
          "pero me funciona y no pienso dejarlo.\n{j}"),
     ],
     'opciones': [
         {'texto': "RESPETAR LA CÁBALA", 'efectos': [('moral', 'j', 5), ('energia', 'j', -5)],
          'titular': "{club} respeta la cábala de {j}",
          'noticia': "El cuerpo técnico le dio permiso a {j} para cumplir su ritual antes de cada "
                     "partido. «Cada uno tiene sus mañas», dijeron."},
         {'texto': "PROHIBIRLA", 'efectos': [('moral', 'j', -5), ('confianza', None, 2)],
          'titular': "Prohibidas las cábalas raras en {club}",
          'noticia': "El técnico de {club} cortó el ritual de {j}: «Aquí se juega con los pies, no con "
                     "supersticiones». El jugador quedó resentido."},
         {'texto': "EXTENDERLA AL PLANTEL", 'efectos': [('moral', 'plantel', 3), ('moral', 'j', 2), ('energia', 'plantel', -3)],
          'titular': "La cábala de {j} contagia a {club}",
          'noticia': "El ritual de {j} se volvió costumbre en {club}: antes del partido, medio plantel "
                     "repite sus vueltas al campo."},
     ]},
    {'id': 'chef_nuevo', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Llegó un chef nuevo a {club}",
     'cuerpo': "El nuevo chef propone cambiar el menú del club por uno más sano: verduras, sopas y "
               "poco dulce. {j} y otros extrañan la comida de siempre. ¿Lo aprobamos?",
     'variantes': [
         ("Llegó un chef nuevo a {club}",
          "El nuevo chef propone cambiar el menú del club por uno más sano: verduras, sopas y "
          "poco dulce. {j} y otros extrañan la comida de siempre. ¿Lo aprobamos?"),
         ("Nuevo menú en {club}: {j} no está convencido",
          "Nos llegó un chef con ideas modernas para la cocina de {club}. {j} probó la primera sopa "
          "y puso cara rara. Necesitamos su visto bueno."),
         ("El chef nuevo de {club} y la queja de {j}",
          "El nuevo chef del club quiere acabar con los fritos y el postre diario. {j} encabezó la "
          "protesta del plantel. Usted decide si seguimos con el cambio."),
     ],
     'opciones': [
         {'texto': "APROBAR EL MENÚ", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 3), ('energia', 'plantel', 5)],
          'titular': "{club} estrena menú saludable",
          'noticia': "El nuevo chef impuso su carta en {club}. El plantel se queja del sabor, pero "
                     "llega con más energía a los entrenamientos."},
         {'texto': "VOLVER AL MENÚ DE ANTES", 'efectos': [('moral', 'plantel', -2), ('energia', 'plantel', -3), ('confianza', None, 2)],
          'titular': "El chef nuevo dura un suspiro en {club}",
          'noticia': "Tras la queja de {j} y compañía, la directiva de {club} volvió al menú de "
                     "siempre. El chef nuevo se despidió con una sopa sin servir."},
         {'texto': "PROBAR UNA SEMANA", 'efectos': [('azar', 0.5, [('moral', 'plantel', 4), ('energia', 'plantel', 4)],
                                                    [('moral', 'plantel', -3), ('energia', 'plantel', -3)])],
          'titular': "Prueba de una semana para el chef de {club}",
          'noticia': "El club le dio siete días de prueba al chef nuevo. {j} será el primero en dar "
                     "su veredicto."},
     ]},
    {'id': 'torneo_videojuegos', 'peso': 6, 'remitente': 'club', 'defecto': 2,
     'elige': lambda e, r: _dos(e, r),
     'asunto': "{j} y {j2}, al torneo de videojuegos hasta tarde",
     'cuerpo': "{j} y {j2} armaron un torneo de videojuegos en la concentración y anoche se les pasó "
               "la hora. Hoy llegaron con sueño. El cuerpo técnico espera su decisión.",
     'variantes': [
         ("{j} y {j2}, al torneo de videojuegos hasta tarde",
          "{j} y {j2} armaron un torneo de videojuegos en la concentración y anoche se les pasó "
          "la hora. Hoy llegaron con sueño. El cuerpo técnico espera su decisión."),
         ("Torneo de videojuegos en {club}: {j} y {j2}, sin dormir",
          "Los muchachos organizaron un torneo de videojuegos en el hotel y {j} con {j2} quedaron "
          "finalistas. La final terminó de madrugada y el entrenamiento los vio bostezar."),
         ("Noche de consola para {j} y {j2}",
          "{j} y {j2} no aparecieron a desayunar: estaban jugando el torneo de videojuegos que "
          "inventó el grupo. El técnico no está para paciencias."),
     ],
     'opciones': [
         {'texto': "DEJARLOS JUGAR", 'efectos': [('energia', 'j', -12), ('energia', 'j2', -12), ('moral', 'j', 4), ('moral', 'j2', 4)],
          'titular': "{j} y {j2} siguen en el torneo de videojuegos",
          'noticia': "El técnico de {club} permisó el torneo nocturno de {j} y {j2}, que siguen "
                     "compitiendo... y trasnochando."},
         {'texto': "PROHIBIR EL TORNEO", 'efectos': [('moral', 'j', -3), ('moral', 'j2', -3), ('energia', 'j', 5), ('energia', 'j2', 5)],
          'titular': "Prohibido el torneo de videojuegos en {club}",
          'noticia': "El cuerpo técnico de {club} canceló el torneo que organizaban {j} y {j2}. "
                     "Los dos duermen ahora lo que antes jugaban."},
         {'texto': "SOLO HASTA MEDIANOCHE", 'efectos': [('moral', 'j', 2), ('moral', 'j2', 2), ('energia', 'j', -5), ('energia', 'j2', -5)],
          'titular': "Toque de queda para {j} y {j2}",
          'noticia': "El técnico de {club} dejó seguir el torneo de videojuegos, pero con horario "
                     "límite. {j} y {j2} aceptaron el pacto."},
     ]},
    {'id': 'tatuaje_escudo', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} se tatuó el escudo y quedó mal escrito",
     'cuerpo': "{j} se hizo un tatuaje del escudo de {club}, pero el tatuador le dejó una letra "
               "cambiada. Las fotos ya circulan en redes y el club quedó en ridículo.",
     'variantes': [
         ("{j} se tatuó el escudo y quedó mal escrito",
          "{j} se hizo un tatuaje del escudo de {club}, pero el tatuador le dejó una letra "
          "cambiada. Las fotos ya circulan en redes y el club quedó en ridículo."),
         ("El tatuaje del escudo de {j} tiene una falta de ortografía",
          "Mire que {j} quiso demostrar amor por {club} y terminó tatuándose el escudo con el "
          "nombre del club mal escrito. La hinchada se lo tomó a burla."),
         ("Error en el tatuaje de {j}: el escudo no dice {club}",
          "{j} llegó al entrenamiento con un tatuaje nuevo del escudo de {club}, mal calcado y con "
          "una letra de menos. El vestuario no le para de contar la anécdota."),
     ],
     'opciones': [
         {'texto': "HACERLO CORREGIR", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -4), ('moral', 'plantel', 2)],
          'titular': "{club} le manda a corregir el tatuaje a {j}",
          'noticia': "El club sancionó a {j} por el tatuaje mal escrito y lo obligó a corregirlo. El "
                     "plantel se burló del episodio durante toda la semana."},
         {'texto': "TOMÁRSELO CON HUMOR", 'efectos': [('moral', 'j', 5), ('moral', 'plantel', 2), ('confianza', None, -2)],
          'titular': "El tatuaje mal escrito de {j} da la vuelta",
          'noticia': "Lejos de sancionarlo, el técnico de {club} se rió del tatuaje de {j}. La "
                     "directiva no le vio gracia al asunto."},
         {'texto': "PROHIBIR TATUAJES", 'efectos': [('moral', 'j', -3), ('moral', 'plantel', -2), ('confianza', None, 2)],
          'titular': "{club} prohíbe los tatuajes a sus jugadores",
          'noticia': "A raíz del tatuaje mal escrito de {j}, la directiva de {club} vetó los tatuajes "
                     "en la plantilla. El gremio de los tatuadores no piensa igual."},
     ]},
    {'id': 'corte_pelo', 'peso': 6, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "El corte de pelo de {j} que nadie perdona",
     'cuerpo': "{j} llegó al entrenamiento con un corte de pelo estrafalario. Medio plantel se ríe y "
               "la mitad se molesta. El club quiere saber qué hacer con la imagen del jugador.",
     'variantes': [
         ("El corte de pelo de {j} que nadie perdona",
          "{j} llegó al entrenamiento con un corte de pelo estrafalario. Medio plantel se ríe y "
          "la mitad se molesta. El club quiere saber qué hacer con la imagen del jugador."),
         ("{j} estrena peinado y {club} no sale de su asombro",
          "{j} se apareció con un corte de pelo que parece un campo de maíz. Los hinchas ya lo "
          "volvieron meme y el cuerpo técnico no sabe dónde mirar."),
         ("Corte de pelo polémico: {j} se planta en {club}",
          "Míster, {j} dice que su nuevo corte de pelo es «moda europea». Los demás dicen que es una "
          "mala idea mal pelada. Necesitamos su postura."),
     ],
     'opciones': [
         {'texto': "OBLIGARLO A RAPARSE", 'efectos': [('moral', 'j', -8), ('moral', 'plantel', 3)],
          'titular': "{club} manda a {j} al peluquero",
          'noticia': "El técnico de {club} lo obligó a raparse después del corte estrafalario. El "
                     "plantel aprobó la medida; {j} se pasó la semana con gorro."},
         {'texto': "DEJARLO ASÍ", 'efectos': [('moral', 'j', 2), ('moral', 'plantel', -2), ('confianza', None, -2)],
          'titular': "El peinado de {j} sigue dando de qué hablar",
          'noticia': "El club dejó que {j} mantuviera su corte de pelo. La imagen del equipo y la "
                     "directiva quedaron salpicadas por las risas."},
         {'texto': "MULTA SIMBÓLICA", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -3), ('moral', 'plantel', 1)],
          'titular': "Multa por el peinado de {j}",
          'noticia': "{j} pagó una multa simbólica por el corte de pelo con el que llegó a {club}. "
                     "El asunto quedó archivado."},
     ]},
    {'id': 'apuesta_perdida', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _dos(e, r),
     'asunto': "{j} perdió la apuesta contra {j2}",
     'cuerpo': "{j} y {j2} apostaron quién hacía más goles en el partidillo del martes. Perdió {j} "
               "y ahora se niega a cumplir la prenda. La apuesta era ir a entrenar con traje y corbata.",
     'variantes': [
         ("{j} perdió la apuesta contra {j2}",
          "{j} y {j2} apostaron quién hacía más goles en el partidillo del martes. Perdió {j} "
          "y ahora se niega a cumplir la prenda. La apuesta era ir a entrenar con traje y corbata."),
         ("Apuesta incumplida: {j} no quiere pagar a {j2}",
          "{j2} le ganó la apuesta a {j} en el partidillo y el perdedor se escabulló. El grupo "
          "quiere que la prenda se cumpla, la cosa era un traje ridículo."),
         ("{j} y {j2} en pleito por una apuesta del entrenamiento",
          "La apuesta era clara: quien perdiera el reto de penaltis se vestía de gala para el "
          "entreno. Perdió {j} y ahora dice que fue en broma. El plantel no opina igual."),
     ],
     'opciones': [
         {'texto': "CUMPLIR LA APUESTA", 'efectos': [('moral', 'j', -4), ('moral', 'j2', 4), ('moral', 'plantel', 2)],
          'titular': "{j} entrena de traje y corbata",
          'noticia': "Por perder la apuesta con {j2}, {j} dirigió parte del entrenamiento vestido de "
                     "gala. El grupo entero se rió del número."},
         {'texto': "PERDONAR LA APUESTA", 'efectos': [('moral', 'j', 3), ('moral', 'j2', -3), ('confianza', None, -2)],
          'titular': "{j} se salva de pagar la apuesta",
          'noticia': "El técnico de {club} exoneró a {j} de cumplir la apuesta con {j2}. En el "
                     "vestuario quedó la sensación de que algunos pagan y otros no."},
     ]},
    {'id': 'cumple_sorpresa', 'peso': 4, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Cumpleaños sorpresa para {j} en el vestuario",
     'cuerpo': "El plantel organizó una sorpresa de cumpleaños para {j} justo antes del entrenamiento: "
               "torta, globos y hasta un regalo. Nos piden el local y un permiso. ¿Qué hacemos?",
     'variantes': [
         ("Cumpleaños sorpresa para {j} en el vestuario",
          "El plantel organizó una sorpresa de cumpleaños para {j} justo antes del entrenamiento: "
          "torta, globos y hasta un regalo. Nos piden el local y un permiso. ¿Qué hacemos?"),
         ("El vestuario quiere celebrar a {j}",
          "Hoy cumple años {j} y sus compañeros se las ingeniaron para armarle una sorpresa en el "
          "vestuario. Solo falta que usted diga si se hace o no."),
         ("{j} cumplió y el plantel pide fiesta",
          "El grupo quiere celebrarle el cumpleaños a {j} antes del entrenamiento, con torta y "
          "globos. El cuerpo técnico espera una respuesta."),
     ],
     'opciones': [
         {'texto': "SUMARSE A LA FIESTA", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 4), ('energia', 'plantel', -5)],
          'titular': "{club} celebra el cumpleaños de {j}",
          'noticia': "El club pagó la torta y el plantel le hizo una fiesta sorpresa a {j}. "
                     "Entrenaron con el estómago lleno y la sonrisa puesta."},
         {'texto': "PROHIBIR LA FIESTA", 'efectos': [('moral', 'plantel', -3), ('moral', 'j', -4), ('confianza', None, 2)],
          'titular': "Sin fiesta de cumpleaños en {club}",
          'noticia': "El técnico de {club} prohibió la celebración sorpresa para {j}: «Primero se "
                     "entrena». El grupo lo tomó a mal."},
         {'texto': "SOLO UNA TORTA", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 1), ('moral', 'j', 2)],
          'titular': "Una torta para {j}, nada de fiesta",
          'noticia': "El club permitió una torta breve para {j}, sin música ni regalos. El homenaje "
                     "duró lo que el café de la mañana."},
     ]},
    {'id': 'chat_filtrado', 'peso': 6, 'remitente': 'prensa', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Se filtró el chat del vestuario de {club}",
     'cuerpo': "Un grupo de mensajes del plantel salió a la luz. En uno, {j} se burla del cuerpo "
               "técnico y de paso del rival. Los hinchas piden explicaciones. ¿Qué dice el club?",
     'variantes': [
         ("Se filtró el chat del vestuario de {club}",
          "Un grupo de mensajes del plantel salió a la luz. En uno, {j} se burla del cuerpo "
          "técnico y de paso del rival. Los hinchas piden explicaciones. ¿Qué dice el club?"),
         ("El chat filtrado: {j} quedó en evidencia",
          "Se conoció un chat del grupo del plantel donde {j} hace chistes sobre el rival y sobre "
          "las tácticas de usted. La prensa ya tiene la captura."),
         ("Polémica en {club} por mensajes filtrados de {j}",
          "Una captura de pantalla del chat del equipo salió de la concentración. En ella {j} "
          "opina de todo y con muy poco respeto. El club debe responder."),
     ],
     'opciones': [
         {'texto': "DESMENTIR Y MULTAR", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -5), ('confianza', None, 2)],
          'titular': "{club} multa a {j} por el chat filtrado",
          'noticia': "El club desmintió la versión oficial, pero sancionó a {j} por los mensajes "
                     "filtrados. La directiva recuperó algo de imagen."},
         {'texto': "DEFENDER AL GRUPO", 'efectos': [('moral', 'plantel', 3), ('confianza', None, -2)],
          'titular': "El técnico defiende a {j} y al vestuario",
          'noticia': "«Son conversaciones privadas», dijo el entrenador de {club} tras la filtración "
                     "del chat de {j}. La directiva no compartió la postura."},
         {'texto': "CERRAR EL CHAT", 'efectos': [('moral', 'plantel', -2), ('moral', 'j', -2), ('confianza', None, 2)],
          'titular': "{club} prohíbe los grupos de chat del plantel",
          'noticia': "Después de la filtración de los mensajes de {j}, {club} cerró los grupos "
                     "internos del plantel. El grupo quedó incómodo."},
     ]},
    {'id': 'novato_paga_cena', 'peso': 5, 'remitente': 'jugador', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r, lambda j: int(j.edad) <= 21),
     'asunto': "{j} debe pagar la cena del grupo",
     'cuerpo': "Míster, la tradición del vestuario es clara: el novato que menos corre paga la cena "
               "del equipo. {j} quedó último y se hace el cansado. ¿Usted qué dice?",
     'variantes': [
         ("{j} debe pagar la cena del grupo",
          "Míster, la tradición del vestuario es clara: el novato que menos corre paga la cena "
          "del equipo. {j} quedó último y se hace el cansado. ¿Usted qué dice?"),
         ("La cena del plantel la paga {j}",
          "Se corrió la prueba de resistencia y {j} acabó de último. Le toca pagar la cena de todo "
          "el grupo, pero dice que su billetera está en huelga."),
         ("Novato en apuros: {j} no quiere invitar",
          "El plantel le recordó a {j} que por ser el más joven le toca invitar la cena. El chico "
          "alega que no le avisaron. El grupo no piensa soltar la prenda."),
     ],
     'opciones': [
         {'texto': "QUE PAGUE LA CENA", 'efectos': [('moral', 'j', -4), ('moral', 'plantel', 3)],
          'titular': "{j} pagó la cena de todo el plantel",
          'noticia': "Cumpliendo la tradición, {j} pagó la cena de sus compañeros. El novato quedó "
                     "con la billetera vacía y el grupo con la panza llena."},
         {'texto': "DIVIDIR LA CUENTA", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 2), ('moral', 'j', 3)],
          'titular': "El club divide la cena del plantel",
          'noticia': "Para no dejar solo a {j}, el club puso su parte y el resto se dividió entre "
                     "varios. La tradición quedó en pausa."},
     ]},
    {'id': 'no_pasan_balon', 'peso': 6, 'remitente': 'club', 'defecto': 2,
     'elige': lambda e, r: _dos(e, r),
     'asunto': "{j} y {j2} no se pasan el balón",
     'cuerpo': "El cuerpo técnico notó que {j} y {j2} juegan para ellos: si uno tiene el balón, el "
               "otro no lo toca. El equipo lo está pagando. ¿Qué hacemos?",
     'variantes': [
         ("{j} y {j2} no se pasan el balón",
          "El cuerpo técnico notó que {j} y {j2} juegan para ellos: si uno tiene el balón, el "
          "otro no lo toca. El equipo lo está pagando. ¿Qué hacemos?"),
         ("Guerra fría en {club}: {j} no le pasa a {j2}",
          "En el último partido {j} se comió tres pases claros para no dárselos a {j2}. Los dos "
          "se miran mal desde hace semanas y el grupo lo nota."),
         ("El vestuario detecta egoísmo entre {j} y {j2}",
          "{j} y {j2} parecen dos equipos distintos dentro del mismo campo: no se buscan y se "
          "reclaman en cada jugada. Falta su intervención."),
     ],
     'opciones': [
         {'texto': "LLAMAR LA ATENCIÓN", 'efectos': [('moral', 'j', -2), ('moral', 'j2', -2), ('moral', 'plantel', 2), ('forma', 'j', 7.5)],
          'titular': "Charla en {club} por el egoísmo de {j} y {j2}",
          'noticia': "El técnico sentó a {j} y {j2} a explicarles que el equipo está por encima de "
                     "sus gustos. Ambos bajaron la cabeza."},
         {'texto': "SENTAR A UNO", 'efectos': [('sancion', 'j', 1), ('moral', 'j', -6), ('moral', 'j2', 3)],
          'titular': "{j} se queda en el banco por egoísta",
          'noticia': "Cansado del nulo entendimiento con {j2}, el entrenador de {club} apartó a {j} "
                     "del próximo partido."},
         {'texto': "PONERLOS DE SOCIOS", 'efectos': [('progreso', 'j', 0.15), ('progreso', 'j2', 0.15), ('energia', 'j', -5), ('energia', 'j2', -5)],
          'titular': "{club} obliga a {j} y {j2} a entrenar juntos",
          'noticia': "El cuerpo técnico mandó a {j} y {j2} a hacer ejercicios de pared en pareja "
                     "hasta que aprendan a encontrarse en el campo."},
     ]},
    {'id': 'capitania_disputa', 'peso': 5, 'remitente': 'club', 'defecto': 2,
     'elige': _capitan_y_rival,
     'asunto': "Brazalete en disputa: {j} contra {j2}",
     'cuerpo': "El brazalete de capitán está en discusión: {j} lo viene portando y {j2} dice que a él "
               "le corresponde por antigüedad. El grupo está dividido. Usted decide.",
     'variantes': [
         ("Brazalete en disputa: {j} contra {j2}",
          "El brazalete de capitán está en discusión: {j} lo viene portando y {j2} dice que a él "
          "le corresponde por antigüedad. El grupo está dividido. Usted decide."),
         ("{j} y {j2} pelean por la capitanía de {club}",
          "La capitanía se volvió tema de vestuario: {j} quiere seguir y {j2} reclama el brazalete "
          "para él. Los compañeros están tomando partido."),
         ("Disputa por el brazalete en {club}: {j} y {j2}",
          "Míster, el grupo se partió en dos: unos quieren a {j} como capitán y otros a {j2}. La "
          "discusión ya pasa de las palabras. Necesitamos su decisión."),
     ],
     'opciones': [
         {'texto': "MANTENER AL CAPITÁN", 'efectos': [('moral', 'j', 4), ('moral', 'j2', -4)],
          'titular': "{j} sigue como capitán de {club}",
          'noticia': "El técnico ratificó a {j} con el brazalete. {j2} encajó el golpe y dejó claro "
                     "que no le gustó la decisión."},
         {'texto': "CAMBIAR DE CAPITÁN", 'efectos': [('capitan', 'j2')],
          'titular': "{j2} es el nuevo capitán de {club}",
          'noticia': "El entrenador le pasó el brazalete a {j2}, por antigüedad. {j} se enteró por "
                     "el grupo de chat y no lo tomó bien."},
         {'texto': "HACER VOTACIÓN", 'efectos': [('confianza', None, 2), ('moral', 'plantel', 2), ('moral', 'j', -1), ('moral', 'j2', -1)],
          'titular': "El plantel de {club} vota al capitán",
          'noticia': "Para no imponer candidato, el cuerpo técnico llevó la capitanía a votación "
                     "del plantel. {j} y {j2} quedaron a la espera del resultado."},
     ]},
    {'id': 'perro_entreno', 'peso': 6, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Un perro se metió al entrenamiento de {club}",
     'cuerpo': "Un perro callejero se metió al campo y no hay quien lo saque: se puso a correr detrás "
               "de {j} y ahora el plantel lo consiente. El entrenamiento se perdió entre risas.",
     'variantes': [
         ("Un perro se metió al entrenamiento de {club}",
          "Un perro callejero se metió al campo y no hay quien lo saque: se puso a correr detrás "
          "de {j} y ahora el plantel lo consiente. El entrenamiento se perdió entre risas."),
         ("Perro en la práctica: {j} terminó perseguido por un callejero",
          "Un perro entró al campo de {club} y eligió a {j} como compañero de juego. El resto del "
          "plantel se olvidó del entrenamiento y lo pasó jugando con el animal."),
         ("{j} y el perro que se coló al entrenamiento",
          "En pleno ejercicio apareció un perro sin dueño y se puso a correr con {j}. El cuerpo "
          "técnico no sabe si sacarlo o adoptarlo como mascota."),
     ],
     'opciones': [
         {'texto': "ADOPTARLO COMO MASCOTA", 'efectos': [('moral', 'plantel', 4), ('energia', 'plantel', -4)],
          'titular': "{club} adopta al perro del entrenamiento",
          'noticia': "El perro que interrumpió la práctica se quedó como mascota oficial de {club}. "
                     "El plantel lo consiente, aunque distrae un poco."},
         {'texto': "SACARLO DEL CAMPO", 'efectos': [('moral', 'plantel', -2), ('confianza', None, 2)],
          'titular': "{club} saca al perro de la práctica",
          'noticia': "El cuerpo técnico de {club} pidió que retiraran al perro que distraía a {j} y "
                     "al grupo. La práctica volvió a la normalidad."},
     ]},
    {'id': 'bus_varado', 'peso': 6, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _dos(e, r),
     'asunto': "El bus de {club} se quedó varado en la carretera",
     'cuerpo': "Camino al estadio, el bus de {club} se varó: humo del motor, llantas calientes y "
               "nadie sabe qué hacer. {j} y {j2} ya proponen bajarse a empujar. Necesitamos su orden.",
     'variantes': [
         ("El bus de {club} se quedó varado en la carretera",
          "Camino al estadio, el bus de {club} se varó: humo del motor, llantas calientes y "
          "nadie sabe qué hacer. {j} y {j2} ya proponen bajarse a empujar. Necesitamos su orden."),
         ("{j} y {j2} piden bajarse del bus varado",
          "El bus del equipo se quedó quieto a mitad de camino y {j} con {j2} quieren seguir a pie "
          "antes de que pase el tiempo. Usted decide cómo llegamos."),
         ("Humo en el bus de {club}: {j} y {j2} buscando salida",
          "El bus se varó por una falla y el plantel quedó mirando el reloj. {j} y {j2} encabezan "
          "la propuesta de bajarse a caminar. Falta su palabra."),
     ],
     'opciones': [
         {'texto': "ESPERAR EN EL BUS", 'efectos': [('energia', 'j', -12), ('energia', 'j2', -12), ('confianza', None, 2)],
          'titular': "{club} espera en el bus varado",
          'noticia': "El plantel de {club} aguantó en el bus mientras llegaba el mecánico. La "
                     "directiva valoró la paciencia; los jugadores llegaron fundidos."},
         {'texto': "PEDIR OTRO TRANSPORTE", 'efectos': [('dinero', 'plantel', -0.002), ('energia', 'j', -4), ('energia', 'j2', -4), ('moral', 'plantel', 2)],
          'titular': "{club} contrata transporte de emergencia",
          'noticia': "Con el bus varado, {club} pagó por unos vehículos de reemplazo. {j} y {j2} "
                     "llegaron a tiempo pero con el bolsillo del club más liviano."},
         {'texto': "IRSE A PIE", 'efectos': [('energia', 'plantel', -10), ('moral', 'plantel', 3)],
          'titular': "El plantel de {club} llega caminando al estadio",
          'noticia': "Ni esperar ni pagar: el plantel de {club} terminó yendo a pie desde el bus "
                     "varado. La hinchada los recibió como héroes."},
     ]},
    {'id': 'vuelo_turbulencia', 'peso': 5, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Turbulencia fuerte en el vuelo de {club}",
     'cuerpo': "El vuelo hacia el partido de visita tuvo una turbulencia terrible: bandejas por el "
               "aire y {j} blancos como la nieve. El avión aterrizó, pero el susto se nota.",
     'variantes': [
         ("Turbulencia fuerte en el vuelo de {club}",
          "El vuelo hacia el partido de visita tuvo una turbulencia terrible: bandejas por el "
          "aire y {j} blancos como la nieve. El avión aterrizó, pero el susto se nota."),
         ("{j} terminó mareado tras el vuelo",
          "El avión de {club} pasó por una turbulencia que levantó a medio plantel del asiento. "
          "{j} fue el más afectado y aún no se recupera."),
         ("Susto en el aire: {j} y la turbulencia del viaje",
          "A mitad de vuelo el avión de {club} se sacudió fuerte y {j} se aferró al asiento. El "
          "cuerpo técnico vigila cómo llega el grupo al partido."),
     ],
     'opciones': [
         {'texto': "REPOSO Y SILENCIO", 'efectos': [('energia', 'j', -8), ('moral', 'j', -2), ('confianza', None, 2)],
          'titular': "{club} le da descanso a {j} tras el vuelo",
          'noticia': "El cuerpo técnico de {club} prefirió que {j} descansara después de la "
                     "turbulencia. El jugador llegó tocado al partido."},
         {'texto': "BROMAS PARA CALMAR", 'efectos': [('moral', 'plantel', 3), ('energia', 'j', -6)],
          'titular': "Bromas en el vuelo para espantar el susto",
          'noticia': "Para levantar el ánimo después de la turbulencia, el grupo se pasó el resto "
                     "del vuelo haciendo chistes con {j}. El susto quedó en anécdota."},
     ]},
    {'id': 'hospital_infantil', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Visita al hospital infantil: {j} está invitado",
     'cuerpo': "Un hospital infantil invitó al plantel a visitar a los niños. {j} es el más "
               "entusiasta, pero la visita cae en plena preparación del partido.",
     'variantes': [
         ("Visita al hospital infantil: {j} está invitado",
          "Un hospital infantil invitó al plantel a visitar a los niños. {j} es el más "
          "entusiasta, pero la visita cae en plena preparación del partido."),
         ("{j} quiere ir al hospital infantil",
          "Los niños del hospital esperan la visita de {club} y {j} ya tiene listos los autógrafos. "
          "El cuerpo técnico duda porque quita tiempo de entrenamiento."),
         ("El hospital infantil espera a {j} y al plantel",
          "Desde el hospital infantil de la ciudad invitaron a {j} y a sus compañeros a compartir una "
          "tarde. La agenda del equipo está apretada."),
     ],
     'opciones': [
         {'texto': "CONFIRMAR LA VISITA", 'efectos': [('moral', 'j', 5), ('moral', 'plantel', 2), ('energia', 'j', -8)],
          'titular': "{j} visita a los niños del hospital",
          'noticia': "{j} y compañía pasaron la tarde con los niños del hospital infantil. El "
                     "jugador volvió cansado pero con el pecho inflado."},
         {'texto': "CANCELAR POR EL PARTIDO", 'efectos': [('confianza', None, -3), ('moral', 'j', -4), ('forma', 'j', 7.5)],
          'titular': "{club} cancela la visita al hospital",
          'noticia': "El club aplazó la visita al hospital infantil para no distraer a {j}. La "
                     "decisión cayó mal en la ciudad."},
         {'texto': "IR SOLO EL TÉCNICO", 'efectos': [('confianza', None, 2), ('moral', 'j', -2), ('moral', 'plantel', 1)],
          'titular': "El técnico de {club} visita solo a los niños",
          'noticia': "Para no tocar al plantel, el entrenador de {club} fue sin {j} al hospital "
                     "infantil. La visita se cumplió a medias."},
     ]},
    {'id': 'charla_exjugador', 'peso': 4, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _dos(e, r, lambda j: int(j.edad) >= 31, lambda j: int(j.edad) <= 21),
     'asunto': "Un exjugador quiere dar una charla a {j} y {j2}",
     'cuerpo': "Un exjugador muy querido en {club} se ofreció a dar una charla sobre presión y "
               "carrera. Propone dirigirse sobre todo a {j} y {j2}. Quiere saber si le abrimos la puerta.",
     'variantes': [
         ("Un exjugador quiere dar una charla a {j} y {j2}",
          "Un exjugador muy querido en {club} se ofreció a dar una charla sobre presión y "
          "carrera. Propone dirigirse sobre todo a {j} y {j2}. Quiere saber si le abrimos la puerta."),
         ("{j} y {j2}, invitados a la charla de un viejo ídolo",
          "Un exjugador de {club} llamó para contar sus batallas al grupo, con {j} y {j2} como "
          "oyentes principales. El cuerpo técnico puede aceptar o dejarlo para después."),
         ("Charla pendiente: exjugador hablará con {j} y {j2}",
          "El exjugador quiere explicarle a {j} y {j2} cómo se sobrevive a una mala racha. Solo "
          "falta el permiso del club."),
     ],
     'opciones': [
         {'texto': "PROGRAMAR LA CHARLA", 'efectos': [('moral', 'plantel', 3), ('moral', 'j', 2), ('progreso', 'j2', 0.15)],
          'titular': "Un exjugador da una charla en {club}",
          'noticia': "El ídolo de antaño compartió su experiencia con {j}, {j2} y el resto del "
                     "plantel. «Escucharlos fue oro puro», aseguró."},
         {'texto': "DEJARLO PARA OTRA", 'efectos': [('confianza', None, 2), ('moral', 'j', -2)],
          'titular': "{club} aplaza la charla del exjugador",
          'noticia': "El club prefirió no interrumpir la semana de trabajo. {j} se quedó con las "
                     "ganas de escuchar al viejo ídolo."},
         {'texto': "CHARLA SOLO DE CAPITANES", 'efectos': [('moral', 'j', 3), ('moral', 'j2', 1), ('moral', 'plantel', -1)],
          'titular': "Charla íntima entre {j}, {j2} y el exjugador",
          'noticia': "La conversación con el exjugador se limitó a {j}, {j2} y otros veteranos. El "
                     "resto del grupo quedó con la sensación de estar por fuera."},
     ]},
    {'id': 'camiseta_rival', 'peso': 5, 'remitente': 'prensa', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} le regaló su camiseta al rival",
     'cuerpo': "Al final del partido, {j} le entregó su camiseta a un jugador del rival. Las fotos "
               "dieron la vuelta y la hinchada de {club} está que trina. ¿Qué postura toma el club?",
     'variantes': [
         ("{j} le regaló su camiseta al rival",
          "Al final del partido, {j} le entregó su camiseta a un jugador del rival. Las fotos "
          "dieron la vuelta y la hinchada de {club} está que trina. ¿Qué postura toma el club?"),
         ("Regalo polémico: la camiseta de {j} se fue al rival",
          "{j} se cambió la camiseta con un rival a la vista de todos y la hinchada no lo perdonó. "
          "En redes piden explicaciones."),
         ("{j} cambió camiseta con el rival y se armó revuelo",
          "La imagen de {j} con la camiseta del rival en la mano ya circula por todos lados. El "
          "club debe decidir si es gesto deportivo o falta de respeto."),
     ],
     'opciones': [
         {'texto': "SANCIONARLO", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -5), ('confianza', None, 2)],
          'titular': "{club} sanciona a {j} por regalar su camiseta",
          'noticia': "El club multó a {j} por intercambiar camiseta con el rival. La hinchada, "
                     "por fin, tuvo a quién señalar."},
         {'texto': "DEFENDER EL GESTO", 'efectos': [('moral', 'j', 4), ('confianza', None, -2)],
          'titular': "El técnico defiende el gesto de {j}",
          'noticia': "«Es un gesto de compañerismo», dijo el entrenador de {club} sobre la camiseta "
                     "que {j} le regaló al rival. La directiva no opinó igual."},
         {'texto': "EXIGIR QUE LA DONEN", 'efectos': [('moral', 'j', -2), ('moral', 'plantel', 2), ('confianza', None, 2)],
          'titular': "{club} manda donar la camiseta del rival",
          'noticia': "Para calmar a la hinchada, el club ordenó que la camiseta del rival se subaste "
                     "con fines benéficos. {j} acató la orden."},
     ]},
    {'id': 'documental_vestuario', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Un documental quiere grabar en el vestuario de {club}",
     'cuerpo': "Una productora quiere grabar un documental dentro del vestuario y seguir a {j} "
               "durante una semana. Dicen que dará visibilidad al club, pero las cámaras molestan.",
     'variantes': [
         ("Un documental quiere grabar en el vestuario de {club}",
          "Una productora quiere grabar un documental dentro del vestuario y seguir a {j} "
          "durante una semana. Dicen que dará visibilidad al club, pero las cámaras molestan."),
         ("{j} será la estrella del documental sobre {club}",
          "Una productora ofreció grabar la intimidad del vestuario de {club} con {j} como "
          "protagonista. El club debate entre la fama y la tranquilidad del grupo."),
         ("Cámaras en {club}: el documental que incomoda a {j}",
          "Quieren filmar el día a día del vestuario y enfocar la cámara en {j}. El jugador no está "
          "seguro y el cuerpo técnico tampoco."),
     ],
     'opciones': [
         {'texto': "ABRIR LAS PUERTAS", 'efectos': [('confianza', None, 3), ('moral', 'plantel', 2), ('energia', 'plantel', -3)],
          'titular': "{club} abre sus puertas a un documental",
          'noticia': "Las cámaras entrarán al vestuario de {club} durante una semana. {j} será el "
                     "hilo conductor; el grupo se tendrá que cuidar de lo que dice."},
         {'texto': "CERRAR LAS PUERTAS", 'efectos': [('confianza', None, -2), ('moral', 'plantel', -1), ('moral', 'j', 2)],
          'titular': "{club} dice no al documental",
          'noticia': "La directiva de {club} rechazó la propuesta del documental. {j} agradeció que "
                     "no hubiera cámaras en el camerino."},
         {'texto': "GRABAR SOLO EL ENTRENO", 'efectos': [('confianza', None, 2), ('energia', 'plantel', -2), ('moral', 'plantel', 1)],
          'titular': "El documental de {club} se limita al campo",
          'noticia': "El club permitió las cámaras solo en los entrenamientos y no en el vestuario. "
                     "La productora aceptó a medias."},
     ]},
    {'id': 'dieta_rota', 'peso': 5, 'remitente': 'medico', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} se saltó la dieta del club",
     'cuerpo': "El cuerpo médico sorprendió a {j} comiéndose una arepa con todo y un postre gigante. "
               "El nutricionista pide mano dura. El jugador dice que «una vez no hace daño».",
     'variantes': [
         ("{j} se saltó la dieta del club",
          "El cuerpo médico sorprendió a {j} comiéndose una arepa con todo y un postre gigante. "
          "El nutricionista pide mano dura. El jugador dice que «una vez no hace daño»."),
         ("Dieta rota: {j} cayó con la comida prohibida",
          "En la revisión de la nevera apareció el envoltorio de un postre que {j} no debía comer. "
          "El cuerpo médico espera una sanción."),
         ("{j} no respetó el menú del club",
          "El nutricionista vio a {j} saliendo de una panadería con una bolsa enorme. La dieta del "
          "club quedó por el suelo y el cuerpo médico lo reporta."),
     ],
     'opciones': [
         {'texto': "MULTA Y DIETA ESTRICTA", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -3), ('energia', 'j', -5)],
          'titular': "{club} multa a {j} por romper la dieta",
          'noticia': "{j} pagó una multa y quedó con dieta vigilada después de la escapada al postre. "
                     "El cuerpo médico quedó satisfecho."},
         {'texto': "AJUSTAR LA DIETA", 'efectos': [('moral', 'j', 2), ('energia', 'j', 5), ('confianza', None, -2)],
          'titular': "El nutricionista de {club} ajusta el menú de {j}",
          'noticia': "Tras la queja de {j}, el cuerpo médico le permitió un día libre en el menú. "
                     "La directiva no vio con buenos ojos la excepción."},
         {'texto': "DÍA LIBRE DE COMIDA", 'efectos': [('moral', 'j', 4), ('energia', 'j', -5), ('moral', 'plantel', 2)],
          'titular': "{club} permite un día de comida libre",
          'noticia': "La dieta de {club} tendrá un día libre semanal, a pedido de {j}. El plantel "
                     "celebró; el nutricionista se fue a llorar a su oficina."},
     ]},
    {'id': 'utilero_renuncia', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "El utilero de {club} renunció por culpa de {j}",
     'cuerpo': "El utilero renunció cansado de que {j} deje el uniforme tirado y los guayos sin limpiar. "
               "Sin él, el vestuario queda patas arriba. ¿Qué hacemos?",
     'variantes': [
         ("El utilero de {club} renunció por culpa de {j}",
          "El utilero renunció cansado de que {j} deje el uniforme tirado y los guayos sin limpiar. "
          "Sin él, el vestuario queda patas arriba. ¿Qué hacemos?"),
         ("{j} espantó al utilero de {club}",
          "Después de una discusión con {j}, el utilero del club presentó su renuncia. El plantel "
          "lo extraña y el orden del vestuario se perdió."),
         ("Sin utilero en {club}: {j} tiene la culpa",
          "El utilero se cansó de recoger la ropa de {j} y se fue. El club debe decidir cómo "
          "resolver el desastre del vestuario."),
     ],
     'opciones': [
         {'texto': "CONVENCERLO DE QUEDARSE", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 2), ('moral', 'j', -2)],
          'titular': "{club} retiene al utilero",
          'noticia': "El club le subió el sueldo al utilero para que no se vaya y le pidió a {j} "
                     "que mejore su comportamiento. El camerino volvió a tener orden."},
         {'texto': "REPARTIR SUS TAREAS", 'efectos': [('moral', 'plantel', -3), ('energia', 'plantel', -3), ('confianza', None, 2)],
          'titular': "El plantel de {club} lava su propia ropa",
          'noticia': "Sin utilero, cada jugador deberá encargarse de su uniforme. {j} y compañía "
                     "descubrieron que el oficio no es tan sencillo."},
         {'texto': "CONTRATAR A OTRO", 'efectos': [('dinero', 'plantel', -0.002), ('confianza', None, 2), ('moral', 'plantel', 1)],
          'titular': "{club} busca utilero nuevo",
          'noticia': "Tras la renuncia, {club} salió a contratar reemplazo. {j} quedó señalado como "
                     "el responsable del despido."},
     ]},
    {'id': 'celular_charla', 'peso': 6, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} atendió el celular en plena charla técnica",
     'cuerpo': "En mitad de la charla técnica, el celular de {j} empezó a sonar y él lo contestó "
               "como si nada. El cuerpo técnico no lo puede creer.",
     'variantes': [
         ("{j} atendió el celular en plena charla técnica",
          "En mitad de la charla técnica, el celular de {j} empezó a sonar y él lo contestó "
          "como si nada. El cuerpo técnico no lo puede creer."),
         ("Celular en la charla: {j} habló en vez de escuchar",
          "Mientras usted explicaba el plan, {j} estaba al teléfono. Los compañeros lo miraron "
          "sin entender y el cuerpo técnico pide castigo."),
         ("{j} interrumpió la charla técnica por una llamada",
          "A {j} se le olvidó silenciar el celular y atendió en plena arenga. La concentración "
          "del grupo se fue al piso."),
     ],
     'opciones': [
         {'texto': "CONFISCAR EL CELULAR", 'efectos': [('sancion', 'j', 1), ('moral', 'j', -6), ('moral', 'plantel', 2)],
          'titular': "{j}, sin celular y sin jugar",
          'noticia': "El técnico de {club} le quitó el celular a {j} y lo apartó un partido por "
                     "atenderlo en plena charla técnica."},
         {'texto': "CHARLA PRIVADA", 'efectos': [('moral', 'j', -2), ('confianza', None, 2)],
          'titular': "Llamado de atención privado para {j}",
          'noticia': "{j} recibió un regaño en privado por el celular en la charla técnica. El "
                     "grupo no volvió a comentar el episodio."},
         {'texto': "MULTA SIMBÓLICA", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -3), ('moral', 'plantel', 1)],
          'titular': "Multa para {j} por el celular",
          'noticia': "{j} pagó una multa simbólica por atender el teléfono durante la charla. El "
                     "cuerpo técnico espera que no se repita."},
     ]},
    {'id': 'psicologo', 'peso': 4, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} no quiere hablar con el psicólogo",
     'cuerpo': "El psicólogo del club quiere una sesión con {j}, que anda cabizbajo. El jugador dice "
               "que no está loco y que no piensa abrir su cabeza. El profesional insiste.",
     'variantes': [
         ("{j} no quiere hablar con el psicólogo",
          "El psicólogo del club quiere una sesión con {j}, que anda cabizbajo. El jugador dice "
          "que no está loco y que no piensa abrir su cabeza. El profesional insiste."),
         ("Sesión de psicólogo: {j} se niega",
          "El departamento de salud mental citó a {j} para una charla. El jugador no se presenta y "
          "el profesional pide apoyo del cuerpo técnico."),
         ("{j} le tiene miedo al diván del club",
          "El psicólogo del club pidió trabajar con {j} por su bajón anímico. {j} asegura que él "
          "está bien y que lo dejen en paz."),
     ],
     'opciones': [
         {'texto': "CONTRATAR AL PSICÓLOGO", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 3), ('moral', 'j', 5)],
          'titular': "{club} refuerza el área de psicología",
          'noticia': "El club renovó al psicólogo y le pidió acompañar a {j}. El jugador terminó "
                     "aceptando las sesiones."},
         {'texto': "CHARLA CON EL TÉCNICO", 'efectos': [('moral', 'j', 2), ('confianza', None, 2)],
          'titular': "El técnico se sienta a hablar con {j}",
          'noticia': "Sin diván ni especialistas, el entrenador de {club} prefirió conversar con {j} "
                     "en el banco del campo. Algo se destrabó."},
         {'texto': "DEJARLO PARA DESPUÉS", 'efectos': [('moral', 'j', -3), ('confianza', None, -2)],
          'titular': "{club} deja sin sesión a {j}",
          'noticia': "{j} rechazó la cita con el psicólogo y el club no insistió. El jugador sigue "
                     "con la cabeza gacha."},
     ]},
    {'id': 'suegra_opina', 'peso': 5, 'remitente': 'prensa', 'defecto': 2,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "La suegra de {j} critica al técnico en televisión",
     'cuerpo': "La suegra de {j} fue a un programa de televisión y pidió más minutos para su yerno: "
               "«El entrenador no lo usa por envidia», dijo. El clip ya es viral.",
     'variantes': [
         ("La suegra de {j} critica al técnico en televisión",
          "La suegra de {j} fue a un programa de televisión y pidió más minutos para su yerno: "
          "«El entrenador no lo usa por envidia», dijo. El clip ya es viral."),
         ("{j}, en medio del pleito de su suegra con el técnico",
          "La suegra de {j} se fue en vivo contra usted por no alinear al jugador. {j} quedó con "
          "la cara roja y la prensa no para de preguntar."),
         ("Opinión de la suegra: {j} pide disculpas por su familia",
          "La suegra de {j} opinó sobre las alineaciones en un programa y armó un escándalo. El "
          "vestuario se ríe, pero la prensa no suelta el tema."),
     ],
     'opciones': [
         {'texto': "RESPONDER CON ELEGANCIA", 'efectos': [('moral', 'j', 2), ('confianza', None, 2)],
          'titular': "El técnico de {club} responde a la suegra de {j}",
          'noticia': "«Agradezco la opinión, pero las alineaciones las decido yo», dijo el entrenador "
                     "de {club} tras los dichos de la suegra de {j}. El jugador respiró."},
         {'texto': "PROHIBIR DECLARACIONES", 'efectos': [('moral', 'j', -4), ('moral', 'plantel', 2)],
          'titular': "{club} prohíbe declaraciones de familiares",
          'noticia': "El club le pidió a {j} que su familia no hable de fútbol en televisión. El "
                     "jugador pagó el plato roto delante del grupo."},
         {'texto': "IGNORAR EL TEMA", 'efectos': [('moral', 'plantel', -1), ('confianza', None, -2)],
          'titular': "Silencio en {club} tras los dichos de la suegra de {j}",
          'noticia': "El club no salió a responder por las declaraciones televisivas de la suegra de "
                     "{j}. El tema quedó flotando en el ambiente."},
     ]},
    {'id': 'idioma_no_entiende', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _extranjero(e, r),
     'asunto': "{j} no entiende las charlas técnicas",
     'cuerpo': "Nos dimos cuenta de que {j} asiente en las charlas pero no entiende casi nada de lo "
               "que usted dice. El chico viene de {pais} y el idioma le está jugando en contra.",
     'variantes': [
         ("{j} no entiende las charlas técnicas",
          "Nos dimos cuenta de que {j} asiente en las charlas pero no entiende casi nada de lo "
          "que usted dice. El chico viene de {pais} y el idioma le está jugando en contra."),
         ("Barrera idiomática: {j}, perdido en las charlas de {club}",
          "{j} llegó de {pais} y todavía no pilla las indicaciones del cuerpo técnico. Asiente por "
          "compromiso y luego corre para donde no es."),
         ("{j} y el idioma: las indicaciones no le llegan",
          "El cuerpo técnico sospecha que {j} no entiende el plan de juego. El jugador es de {pais} y "
          "solo se ríe cuando todos se ríen."),
     ],
     'opciones': [
         {'texto': "CONSEGUIRLE PROFESOR", 'efectos': [('dinero', 'plantel', -0.002), ('progreso', 'j', 0.15), ('moral', 'j', 4)],
          'titular': "{club} le pone profesor de idiomas a {j}",
          'noticia': "El club contrató a un profesor para {j}, que viene de {pais}. «Ya entiendo las "
                     "charlas», contó el jugador días después."},
         {'texto': "HABLAR MÁS DESPACIO", 'efectos': [('moral', 'j', 2), ('forma', 'j', 7.5)],
          'titular': "El técnico de {club} habla despacio para {j}",
          'noticia': "El entrenador adoptó el hábito de dar las indicaciones con calma para que {j} "
                     "lo entienda. El resto del plantel se suma a la paciencia."},
         {'texto': "USAR SEÑAS EN LA CHARLA", 'efectos': [('moral', 'plantel', 2), ('moral', 'j', -2), ('confianza', None, -2)],
          'titular': "Señas y dibujos: nueva charla técnica en {club}",
          'noticia': "Para explicarle el plan a {j}, el cuerpo técnico recurrió a gestos y "
                     "dibujos. La charla se volvió un teatro y a la directiva no le gustó."},
     ]},
    {'id': 'clima_extremo', 'peso': 5, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Clima extremo en {club}: {j} no aguanta el calor",
     'cuerpo': "El termómetro marcó cuarenta grados en la práctica y {j} se derritió a los diez "
               "minutos. ¿Seguimos entrenando igual, movemos al gimnasio o suspendemos?",
     'variantes': [
         ("Clima extremo en {club}: {j} no aguanta el calor",
          "El termómetro marcó cuarenta grados en la práctica y {j} se derritió a los diez "
          "minutos. ¿Seguimos entrenando igual, movemos al gimnasio o suspendemos?"),
         ("Calor sofocante en {club}: {j} pide tregua",
          "La práctica de hoy fue un horno y {j} terminó tirado en la grama. El cuerpo técnico "
          "debe decidir cómo seguir con este clima."),
         ("Temporada de calor en {club}: {j} no da más",
          "Con el sol a todo dar, {j} y el plantel entrenaron a duras penas. ¿Qué hacemos con el "
          "entrenamiento de esta semana?"),
     ],
     'opciones': [
         {'texto': "ENTRENAR IGUAL", 'efectos': [('energia', 'plantel', -8), ('forma', 'plantel', 7.5)],
          'titular': "{club} entrena bajo el sol a todo dar",
          'noticia': "Pese al calor, el plantel de {club} completó la práctica. {j} terminó "
                     "fundido y con la camiseta empapada."},
         {'texto': "MOVER AL GIMNASIO", 'efectos': [('dinero', 'plantel', -0.002), ('energia', 'plantel', 5), ('moral', 'plantel', -2)],
          'titular': "El plantel de {club} se refugia en el gimnasio",
          'noticia': "El calor obligó a {club} a cambiar el campo por el gimnasio. La hidratación "
                     "corrió por cuenta del club."},
         {'texto': "SUSPENDER EL ENTRENO", 'efectos': [('moral', 'plantel', 3), ('forma', 'j', 5.0), ('confianza', None, -2)],
          'titular': "{club} suspende la práctica por el calor",
          'noticia': "El cuerpo técnico levantó el entrenamiento por las altas temperaturas. {j} "
                     "aprovechó para descansar; la directiva frunció el ceño."},
     ]},
    {'id': 'cambiar_numero', 'peso': 5, 'remitente': 'jugador', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} quiere cambiar de número",
     'cuerpo': "Míster, quiero cambiar el número de la camiseta. El que tengo me trae mala suerte "
               "y el que quiero está libre. Sé que hay que rehacer camisetas.\n{j}",
     'variantes': [
         ("{j} quiere cambiar de número",
          "Míster, quiero cambiar el número de la camiseta. El que tengo me trae mala suerte "
          "y el que quiero está libre. Sé que hay que rehacer camisetas.\n{j}"),
         ("Cambio de dorsal: {j} pide el número que le falta",
          "Míster, le pido un favor: déjeme cambiar el número. El actual no me gusta y creo que "
          "con otro me cambia la suerte.\n{j}"),
         ("{j} y el número de camiseta que le hace falta",
          "Míster, quiero que el grupo me conozca por otro número. El mío está gastado y no me "
          "siento igual.\n{j}"),
     ],
     'opciones': [
         {'texto': "DARLE EL NÚMERO", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'j', 5)],
          'titular': "{j} estrena número de camiseta",
          'noticia': "El club mandó a rehacer las camisetas para {j}, que tendrá número nuevo. El "
                     "jugador dice que ya se siente otro."},
         {'texto': "NEGARLE EL CAMBIO", 'efectos': [('moral', 'j', -4), ('moral', 'plantel', 1), ('confianza', None, 2)],
          'titular': "{j} se queda con su número",
          'noticia': "El técnico de {club} le negó el cambio de número a {j}: «La suerte la da el "
                     "trabajo». El vestuario apoyó la medida."},
         {'texto': "SORTEAR EL DORSAL", 'efectos': [('moral', 'plantel', 2), ('moral', 'j', -1)],
          'titular': "Los números de {club} se sortean esta semana",
          'noticia': "Para no dar privilegios, el club sorteará los dorsales entre los jugadores. {j} "
                     "no quedó del todo conforme."},
     ]},
    {'id': 'reto_viral', 'peso': 6, 'remitente': 'prensa', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} y el reto viral que se volvió tendencia",
     'cuerpo': "{j} grabó un reto viral junto a sus compañeros y la hinchada lo celebró. Al club le "
               "preocupa que se distraigan en semana de partido. ¿Qué dice el técnico?",
     'variantes': [
         ("{j} y el reto viral que se volvió tendencia",
          "{j} grabó un reto viral junto a sus compañeros y la hinchada lo celebró. Al club le "
          "preocupa que se distraigan en semana de partido. ¿Qué dice el técnico?"),
         ("Reto viral en {club}: {j} arrastra a medio plantel",
          "{j} inventó un reto de baile para redes y medio vestuario lo siguió. Las vistas suben, "
          "pero el cuerpo técnico está que hierve."),
         ("{j} graba retos virales antes del partido",
          "En el camerino, {j} se la pasa grabando retos para sus redes. La hinchada aplaude y la "
          "directiva pregunta si eso no distrae."),
     ],
     'opciones': [
         {'texto': "SUMARSE AL RETO", 'efectos': [('moral', 'plantel', 3), ('confianza', None, 2), ('energia', 'plantel', -4)],
          'titular': "El vestuario de {club} se suma al reto de {j}",
          'noticia': "El técnico de {club} terminó participando en el reto viral de {j}. La hinchada "
                     "se divirtió; el plantel llegó algo distraído."},
         {'texto': "PROHIBIR REDES", 'efectos': [('moral', 'j', -3), ('moral', 'plantel', -2), ('confianza', None, 2)],
          'titular': "{club} prohíbe los retos virales",
          'noticia': "La directiva de {club} cerró las redes de {j} y compañía en plena semana de "
                     "partido. El grupo refunfuñó."},
         {'texto': "HACERLO CON HINCHADA", 'efectos': [('moral', 'j', 3), ('confianza', None, 2), ('energia', 'j', -5)],
          'titular': "{j} graba su reto con los hinchas",
          'noticia': "El club autorizó a {j} a grabar su reto viral, pero solo en el estadio y con "
                     "aficionados. La jornada se alargó un poco."},
     ]},
    {'id': 'maleta_perdida', 'peso': 4, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "La maleta de {j} se perdió en el aeropuerto",
     'cuerpo': "El aeropuerto extravió la maleta de {j}: llegó a la concentración con lo puesto. El "
               "jugador pide que el club le resuelva antes del partido.",
     'variantes': [
         ("La maleta de {j} se perdió en el aeropuerto",
          "El aeropuerto extravió la maleta de {j}: llegó a la concentración con lo puesto. El "
          "jugador pide que el club le resuelva antes del partido."),
         ("{j} llegó sin equipaje a la concentración",
          "A {j} le perdieron la maleta en el viaje y no tiene ni guayos ni ropa de entrenamiento. "
          "El club debe decidir cómo ayudarlo."),
         ("Sin maleta: {j} pide ropa prestada en {club}",
          "Las aerolíneas perdieron el equipaje de {j} y el chico está de mal humor. La ropa de "
          "entrenamiento quedó en otro país."),
     ],
     'opciones': [
         {'texto': "PRESTARLE ROPA", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'j', 5), ('moral', 'plantel', 1)],
          'titular': "{club} le presta ropa a {j}",
          'noticia': "Después de la pérdida de su maleta, {club} le compró ropa nueva a {j}. El "
                     "jugador llegó al partido sin excusas."},
         {'texto': "QUE COMPRE LO SUYO", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'j', 3)],
          'titular': "{j} se equipa por su cuenta",
          'noticia': "{j} salió a comprar ropa y guayos tras perder su maleta; el club le arreglará "
                     "después el gasto."},
         {'texto': "ESPERAR EL EQUIPAJE", 'efectos': [('energia', 'j', -5), ('moral', 'j', -3)],
          'titular': "{j} entrena con lo que tiene",
          'noticia': "El club decidió esperar a que apareciera la maleta de {j}, que entrenó con ropa "
                     "prestada y mal humor."},
     ]},
    {'id': 'siesta_bus', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} se quedó dormido y se pasó de la parada",
     'cuerpo': "En el bus de regreso, {j} se durmió como un tronco y se pasó tres cuadras de la "
               "parada. Lo dejaron en la terminal y llegó una hora tarde a casa.",
     'variantes': [
         ("{j} se quedó dormido y se pasó de la parada",
          "En el bus de regreso, {j} se durmió como un tronco y se pasó tres cuadras de la "
          "parada. Lo dejaron en la terminal y llegó una hora tarde a casa."),
         ("Siesta de {j} en el bus terminó en anécdota",
          "{j} se durmió en el bus del equipo y el conductor lo despertó en el patio de la base. "
          "El grupo no le para de sacar cargos."),
         ("{j} y la siesta que casi lo lleva a otra ciudad",
          "El plantel se bajó en la sede y {j} siguió dormido hasta el terminal. El cuerpo "
          "técnico se pregunta si está bien."),
     ],
     'opciones': [
         {'texto': "REÍRSE DEL ASUNTO", 'efectos': [('moral', 'plantel', 3), ('moral', 'j', -3)],
          'titular': "La siesta de {j} da risa en {club}",
          'noticia': "El plantel convirtió el dormitorio de {j} en chiste oficial. El jugador se "
                     "lo tomó a mal y jura que no vuelve a dormirse."},
         {'texto': "MULTAR POR DORMILÓN", 'efectos': [('dinero', 'j', 0.01), ('moral', 'j', -4), ('moral', 'plantel', 1)],
          'titular': "Multa para {j} por quedarse dormido",
          'noticia': "El club multó a {j} por pasarse de la parada y llegar tarde. El grupo aprobó "
                     "la sanción con risas."},
         {'texto': "REVISAR LAS RUTAS", 'efectos': [('confianza', None, 2), ('moral', 'j', 1)],
          'titular': "{club} revisa los recorridos del bus",
          'noticia': "Para que nadie se pierda como {j}, el club revisó los horarios del bus. El "
                     "jugador agradeció el detalle."},
     ]},
    {'id': 'cafe_termo', 'peso': 4, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} y el termo de café que nadie suelta",
     'cuerpo': "{j} trajo un termo gigante de café y se lo pasa tomando todo el día. El cuerpo médico "
               "dice que tanta taza le quita sueño; el plantel ya quiere uno igual.",
     'variantes': [
         ("{j} y el termo de café que nadie suelta",
          "{j} trajo un termo gigante de café y se lo pasa tomando todo el día. El cuerpo médico "
          "dice que tanta taza le quita sueño; el plantel ya quiere uno igual."),
         ("El termo de {j} se volvió el favorito del vestuario",
          "Desde que {j} llegó con su termo de café, medio plantel anda tomando tinto a toda hora. "
          "El médico pone el grito en el cielo."),
         ("{j} y su termo: mucho café en {club}",
          "{j} no suelta el termo de café ni en la charla técnica. El plantel lo imitó y el cuerpo "
          "médico advierte que alguien va a dormir mal."),
     ],
     'opciones': [
         {'texto': "APROBAR EL TERMO", 'efectos': [('moral', 'plantel', 2), ('energia', 'plantel', 5)],
          'titular': "{club} adopta el termo de café de {j}",
          'noticia': "El termo de {j} se volvió costumbre en {club}. El plantel arranca los "
                     "entrenamientos con más chispa; el médico mira para otro lado."},
         {'texto': "PROHIBIR CAFEÍNA", 'efectos': [('energia', 'plantel', -3), ('moral', 'plantel', -2), ('forma', 'plantel', 5.0)],
          'titular': "{club} corta la caféína en el vestuario",
          'noticia': "Siguiendo al médico, {club} prohibió el termo de {j}. El grupo quedó dormido "
                     "en la charla técnica."},
         {'texto': "TERMO PARA CAPITANES", 'efectos': [('moral', 'j', 3), ('moral', 'plantel', -2)],
          'titular': "El termo de {j} queda para los capitanes",
          'noticia': "Para reducir el consumo, el club dejó el termo de {j} solo en manos del "
                     "líder del equipo. El resto del plantel armó revuelo."},
     ]},
    {'id': 'baile_celebracion', 'peso': 5, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} ensayó un baile para celebrar los goles",
     'cuerpo': "{j} convenció al plantel de ensayar una coreografía para celebrar los goles. La "
               "directiva teme que el ridículo se vuelva meme; el grupo está emocionado.",
     'variantes': [
         ("{j} ensayó un baile para celebrar los goles",
          "{j} convenció al plantel de ensayar una coreografía para celebrar los goles. La "
          "directiva teme que el ridículo se vuelva meme; el grupo está emocionado."),
         ("El baile de {j}: {club} ensaya la celebración",
          "{j} armó una coreografía para celebrar cada gol y ya ensayó a medio equipo. La "
          "directiva no sabe si aplaudir o prohibir."),
         ("Coreografía en {club}: {j} quiere bailar el gol",
          "Entre bromas, {j} puso a todo el plantel a practicar un baile de celebración. El "
          "cuerpo técnico duda de que esto ayude a concentrarse."),
     ],
     'opciones': [
         {'texto': "ENSAYAR EL BAILE", 'efectos': [('moral', 'plantel', 4), ('energia', 'plantel', -4), ('forma', 'plantel', 5.0)],
          'titular': "El baile de {j} se ensaya en {club}",
          'noticia': "El plantel de {club} practicó la coreografía que inventó {j}. El grupo se "
                     "divierte, aunque termina algo cansado."},
         {'texto': "CANCELAR EL BAILE", 'efectos': [('moral', 'plantel', -3), ('confianza', None, 2)],
          'titular': "{club} prohíbe la coreografía de {j}",
          'noticia': "El técnico de {club} cortó el baile de {j}: «Los goles se celebran corriendo "
                     "a abrazarse». El grupo quedó con la espina."},
         {'texto': "BAILE SOLO SI GANAN", 'efectos': [('moral', 'plantel', 2), ('confianza', None, 2), ('moral', 'j', -1)],
          'titular': "El baile de {j}, solo con victoria",
          'noticia': "El club permitió la coreografía de {j} con una condición: solo se baila si "
                     "ganan. La directiva quedó tranquila y el grupo con una motivación extra."},
     ]},
    {'id': 'botas_nuevas', 'peso': 5, 'remitente': 'medico', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} estrenó guayos nuevos y se ampolló",
     'cuerpo': "{j} estrenó un par de guayos nuevos a medio entrenamiento y terminó con ampollas en "
               "los dos pies. El médico dice que no aguanta el partido así.",
     'variantes': [
         ("{j} estrenó guayos nuevos y se ampolló",
          "{j} estrenó un par de guayos nuevos a medio entrenamiento y terminó con ampollas en "
          "los dos pies. El médico dice que no aguanta el partido así."),
         ("Ampollas para {j} por estrenar guayos",
          "{j} quiso lucir guayos nuevos en la práctica y ahora camina como un pato. El cuerpo "
          "médico le pide cambiar de calzado."),
         ("{j} no aguanta los guayos nuevos",
          "El estreno de los guayos de {j} salió caro: dos ampollas del tamaño de una moneda. El "
          "cuerpo técnico debe decidir si juega así o no."),
     ],
     'opciones': [
         {'texto': "USARLOS IGUAL", 'efectos': [('forma', 'j', 5.0), ('energia', 'j', -8)],
          'titular': "{j} juega con los guayos nuevos",
          'noticia': "{j} aguantó las ampollas para estrenar sus guayos nuevos. El médico lo miró "
                     "con cara de desaprobación."},
         {'texto': "CAMBIAR DE GUAYOS", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'j', 2), ('forma', 'j', 7.5)],
          'titular': "{club} le consigue guayos cómodos a {j}",
          'noticia': "El club le compró otros guayos a {j} para que no juegue con ampollas. El "
                     "jugador ya entrena sin molestias."},
         {'texto': "ENTRENAR DESCALZO", 'efectos': [('moral', 'j', 2), ('energia', 'j', -3)],
          'titular': "{j} entrena por cuenta propia sin guayos",
          'noticia': "Para no pagar guayos nuevos, {j} improvisó una práctica descalzo. El grupo se "
                     "rió y el médico se fue."},
     ]},
    {'id': 'foto_oficial', 'peso': 4, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "La foto oficial de {club} salió con {j} haciendo una pose rara",
     'cuerpo': "En la foto oficial del equipo, {j} salió con los dedos en la cara y la sonrisa torcida. "
               "La directiva quiere repetirla; el grupo se ríe de la imagen.",
     'variantes': [
         ("La foto oficial de {club} salió con {j} haciendo una pose rara",
          "En la foto oficial del equipo, {j} salió con los dedos en la cara y la sonrisa torcida. "
          "La directiva quiere repetirla; el grupo se ríe de la imagen."),
         ("{j} arruinó la foto oficial de {club}",
          "La foto oficial quedó con {j} haciendo caras en plena primera línea. El club discute si "
          "publicarla así o repetir la sesión."),
         ("Pose polémica de {j} en la foto del equipo",
          "Mientras todos posaban serios, {j} salió con una pose de chiste. La directiva está "
          "indignada y el vestuario encantado."),
     ],
     'opciones': [
         {'texto': "PROHIBIR LA POSE", 'efectos': [('moral', 'j', -3), ('confianza', None, 2)],
          'titular': "{club} repite la foto oficial sin {j} de broma",
          'noticia': "El club volvió a fotografiar al plantel después de la pose de {j}. El jugador "
                     "se quedó con las ganas de salir en la versión final."},
         {'texto': "REPETIR LA FOTO", 'efectos': [('moral', 'plantel', 2), ('energia', 'plantel', -3)],
          'titular': "Nueva sesión de foto oficial en {club}",
          'noticia': "La foto oficial de {club} se repetirá por la pose de {j}. El plantel pasó la "
                     "mañana posando otra vez."},
         {'texto': "PUBLICARLA IGUAL", 'efectos': [('moral', 'plantel', 3), ('confianza', None, -2)],
          'titular': "La foto oficial de {club} saldrá con la pose de {j}",
          'noticia': "La directiva publicó la foto con {j} haciendo su pose. Las redes se rieron; "
                     "los patrocinadores no tanto."},
     ]},
    {'id': 'cambio_posicion', 'peso': 5, 'remitente': 'jugador', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "{j} quiere jugar en otra posición",
     'cuerpo': "Míster, me siento cómodo en otra zona del campo. Llevo tiempo pensándolo y quiero "
               "probarme ahí. Si no funciona, vuelvo.\n{j}",
     'variantes': [
         ("{j} quiere jugar en otra posición",
          "Míster, me siento cómodo en otra zona del campo. Llevo tiempo pensándolo y quiero "
          "probarme ahí. Si no funciona, vuelvo.\n{j}"),
         ("Cambio de puesto: {j} pide una oportunidad",
          "Míster, quiero probar en otra posición del campo. Creo que ahí puedo dar más y el "
          "equipo lo puede aprovechar.\n{j}"),
         ("{j} no se siente bien en su puesto actual",
          "Míster, le pido que me pruebe en otra zona del campo. En la actual no me estoy "
          "sintiendo cómodo y quiero demostrarle que puedo.\n{j}"),
     ],
     'opciones': [
         {'texto': "PROBARLO EN OTRA ZONA", 'efectos': [('progreso', 'j', 0.15), ('forma', 'j', 5.0), ('moral', 'j', 4)],
          'titular': "{j} cambia de posición en {club}",
          'noticia': "El técnico de {club} le dio la oportunidad a {j} de probarse en una nueva "
                     "posición. El jugador anda feliz."},
         {'texto': "MANTENER SU POSICIÓN", 'efectos': [('moral', 'j', -4), ('confianza', None, 2)],
          'titular': "{j} se queda en su posición",
          'noticia': "El entrenador no movió a {j} de su puesto: «Aquí se juega donde el equipo "
                     "necesita». Al jugador no le gustó la respuesta."},
         {'texto': "PROMETERLE OPORTUNIDAD", 'efectos': [('moral', 'j', 5), ('promesa', 'j', {'tipo': 'minutos', 'jornadas': 3, 'falla': -12})],
          'titular': "{club} le promete minutos a {j} en otra posición",
          'noticia': "Para calmarlo, el técnico de {club} le prometió a {j} una oportunidad en su "
                     "nueva posición en las próximas jornadas."},
     ]},
    {'id': 'representante', 'peso': 5, 'remitente': 'jugador', 'defecto': 2,
     'elige': lambda e, r: _uno(e, r, lambda j: j.personalidad == 'mercenario'),
     'asunto': "El representante de {j} quiere una reunión con {club}",
     'cuerpo': "Míster, mi representante dice que tiene propuestas y quiere hablar con el club esta "
               "semana. Yo estoy entrenando tranquilo, pero él insiste.\n{j}",
     'variantes': [
         ("El representante de {j} quiere una reunión con {club}",
          "Míster, mi representante dice que tiene propuestas y quiere hablar con el club esta "
          "semana. Yo estoy entrenando tranquilo, pero él insiste.\n{j}"),
         ("{j}: mi agente quiere sentarse con ustedes",
          "Míster, mi agente llamó otra vez porque tiene ofertas sobre la mesa. Dice que si me "
          "quieren, tendrán que reunirse con él.\n{j}"),
         ("Reunión de representante: {j} y las ofertas de afuera",
          "Míster, mi representante no para de llamar. Quiere una cita con el club y dice que "
          "hay equipos interesados en mí.\n{j}"),
     ],
     'opciones': [
         {'texto': "REUNIRSE CON EL AGENTE", 'efectos': [('moral', 'j', 3), ('confianza', None, 2)],
          'titular': "{club} se reúne con el representante de {j}",
          'noticia': "La directiva de {club} escuchó al representante de {j}. El jugador quedó más "
                     "tranquilo, aunque no se prometió nada."},
         {'texto': "IGNORAR AL AGENTE", 'efectos': [('moral', 'j', -5), ('forma', 'j', 5.0)],
          'titular': "{club} no atiende al representante de {j}",
          'noticia': "El club le cerró la puerta al representante de {j}. El jugador se quedó con "
                     "la cabeza en las ofertas y su rendimiento lo nota."},
         {'texto': "PEDIRLE LEALTAD", 'efectos': [('moral', 'j', 1), ('moral', 'plantel', 2), ('confianza', None, -2)],
          'titular': "El técnico de {club} le pide lealtad a {j}",
          'noticia': "«Mientras estés aquí, entrena y calla», le dijo el entrenador a {j} sobre los "
                     "dichos del representante. El jugador aceptó a regañadientes."},
     ]},
    {'id': 'campana_entreno', 'peso': 4, 'remitente': 'club', 'defecto': 1,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Se perdieron la campana del entrenamiento en {club}",
     'cuerpo': "La campana que marca el final de cada ejercicio desapareció. {j} jura que no tiene "
               "idea, pero el plantel lo mira a él. Sin campana, el entreno se estira.",
     'variantes': [
         ("Se perdieron la campana del entrenamiento en {club}",
          "La campana que marca el final de cada ejercicio desapareció. {j} jura que no tiene "
          "idea, pero el plantel lo mira a él. Sin campana, el entreno se estira."),
         ("La campana de {club} voló y {j} quedó señalado",
          "Nadie sabe dónde está la campana del entrenamiento. {j} fue el último en usarla y el "
          "grupo ya lo está culpando."),
         ("Sin campana en {club}: {j} tiene la última palabra",
          "La campana del cuerpo técnico desapareció y {j} dice que la vio por última vez. El "
          "entrenamiento no termina y la directiva pregunta."),
     ],
     'opciones': [
         {'texto': "COMPRAR OTRA", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 1)],
          'titular': "{club} compra una campana nueva",
          'noticia': "El club repuso la campana del entrenamiento sin hacer más preguntas. {j} "
                     "respiró tranquilo."},
         {'texto': "SEGUIR SIN CAMPANA", 'efectos': [('moral', 'plantel', -2), ('energia', 'plantel', -3)],
          'titular': "{club} entrena a puro grito",
          'noticia': "Sin campana, el cuerpo técnico de {club} dirige los ejercicios a gritos. El "
                     "plantel termina más cansado."},
         {'texto': "USAR EL SILBATO DEL DT", 'efectos': [('moral', 'plantel', 2), ('confianza', None, 2)],
          'titular': "El silbato del técnico reemplaza la campana en {club}",
          'noticia': "El entrenador de {club} prestó su silbato para marcar los tiempos. El grupo "
                     "se rió de las pequeñas pitadas."},
     ]},
    {'id': 'serenata_vestuario', 'peso': 4, 'remitente': 'club', 'defecto': 0,
     'elige': lambda e, r: _uno(e, r),
     'asunto': "Una serenata llegó al vestuario de {club}",
     'cuerpo': "Alguien contrató una serenata para el cumpleaños de {j} y el grupo musical apareció "
               "en pleno vestuario. La directiva no sabe quién autorizó semejante ruido.",
     'variantes': [
         ("Una serenata llegó al vestuario de {club}",
          "Alguien contrató una serenata para el cumpleaños de {j} y el grupo musical apareció "
          "en pleno vestuario. La directiva no sabe quién autorizó semejante ruido."),
         ("Serenata sorpresa en {club}: {j} quedó sin palabras",
          "Un grupo de músicos entró al vestuario cantándole a {j} y el plantel terminó bailando. "
          "El cuerpo técnico quiere saber quién pagó."),
         ("{j} y la serenata que llegó a la concentración",
          "Llegó una serenata al camerino y todos apuntaron a {j}. El homenaje duró media hora y "
          "el entrenamiento se atrasó."),
     ],
     'opciones': [
         {'texto': "DEJAR LA SERENATA", 'efectos': [('moral', 'plantel', 4), ('energia', 'plantel', -3)],
          'titular': "{j} recibe serenata en el vestuario de {club}",
          'noticia': "El plantel se sumó a la serenata que llegó para {j}. El grupo quedó contento, "
                     "aunque el entrenamiento arrancó tarde."},
         {'texto': "CORTAR LA SERENATA", 'efectos': [('moral', 'plantel', -3), ('confianza', None, 2)],
          'titular': "{club} saca a los músicos del vestuario",
          'noticia': "El cuerpo técnico echó a la serenata de {j} por interrumpir la concentración. "
                     "El grupo quedó molesto."},
         {'texto': "PAGARLA EL CLUB", 'efectos': [('dinero', 'plantel', -0.002), ('moral', 'plantel', 3), ('confianza', None, 2)],
          'titular': "{club} asume el costo de la serenata de {j}",
          'noticia': "La directiva terminó pagando la serenata de {j} para no quedar mal. El "
                     "vestuario aplaudió el gesto."},
     ]},
]
