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
RECUERDA = 120
JORNADAS_RECUERDO = 5           # jornadas después de un pronóstico o pedido de tiempo para recordarlo
GUINO = {'elogioso': .93, 'motivador': .96, 'provocador': 1.08, 'agresivo': 1.12, 'ironico': 1.05}   # × el sueldo que te pide

# Frases que dejan memoria en la prensa (5 jornadas después te preguntan cómo salió)
_TEMAS_MEMORIA = ('llega', 'caro', 'reemplazo', 'salto', 'joven', 'veterano', 'repetido', 'pase_debut', 'pase_sequia', 'pase_suplente')
_TEMAS_CON_JUGADOR = ('renueva', 'rechazo', 'pase_debut', 'pase_primer_gol', 'pase_doblete', 'pase_sequia',
                      'pase_revalorizado', 'pase_devaluado', 'pase_suplente', 'pase_lesion', 'pase_contra_ex',
                      'pase_gol_ex', 'pase_reemplazo_rinde', 'pase_reemplazo_falla', 'recuerdo_apuesta_ok',
                      'recuerdo_apuesta_mal', 'recuerdo_tiempo_ok', 'recuerdo_tiempo_mal')

# {n} el jugador, {otro} el compañero o el que se fue, {club} el tuyo, {de}/{a} el otro club, {puesto}, {monto}, {cuantos}, {edad}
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
        ("En {de} dicen que {club} preguntó por {n}. ¿Están cerca del acuerdo?",
         {'elogioso': "Si viene, dará un salto al plantel. Me encanta su juego.", 'diplomatico': "Respeto a {de} y a su contrato. No daré detalles.",
          'ironico': "Si está tan cerca, avíseme para ir poniendo la silla.", 'provocador': "En {de} hablan mucho y juegan poco. Ya se verá."}),
    ],
    'renueva': [
        ("Se habla de la renovación de {n}. ¿Se queda en {club}?",
         {'elogioso': "Quiero que se quede. Es de los que hacen mejor al resto.", 'diplomatico': "Hay buena voluntad de las dos partes. Vamos sin prisa.",
          'provocador': "La puerta está abierta para entrar y también para salir.", 'evasivo': "Eso se habla en privado, no aquí."}),
        ("{n} todavía no firma su nuevo contrato. ¿Le preocupa perderlo?",
         {'motivador': "No. Sabe lo que estamos construyendo y quiere ser parte.", 'humilde': "Claro que sí. Es importante y vamos a hacer el esfuerzo.",
          'agresivo': "Aquí juega el que quiere estar. El que no, que lo diga.", 'evasivo': "Cuando haya noticias, se las daremos."}),
        ("La hinchada pide que renueven a {n} cuanto antes. ¿Qué les responde?",
         {'elogioso': "Coincido con la gente: es clave para este equipo.", 'diplomatico': "La directiva trabaja en ello con calma y seriedad.",
          'provocador': "Que no se preocupen: nadie es imprescindible aquí.", 'humilde': "Ojalá firme pronto. Lo necesitamos con la cabeza aquí."}),
        ("¿Es cierto que la renovación de {n} se frenó por dinero?",
         {'motivador': "Él sabe que aquí va a pelear cosas grandes. Llegaremos a un acuerdo.", 'diplomatico': "No hablo de cifras en público. Todo va bien.",
          'agresivo': "Si piensa más en la billetera que en la camiseta, mal vamos.", 'evasivo': "De contratos se encarga el club, no yo."}),
    ],
    'rechazo': [
        ("{a} vino por {n} y usted dijo que no. ¿Era intocable?",
         {'elogioso': "Para mí, sí. Jugadores así no se venden.", 'diplomatico': "La oferta no era buena para el club. Nada más.",
          'provocador': "Que {a} se busque el suyo. Este es nuestro.", 'humilde': "Lo pensamos mucho. También entiendo que al jugador le ilusione."}),
        ("Rechazaron la oferta de {a} por {n}. ¿El jugador quería irse?",
         {'motivador': "Quiere ganar aquí. Lo veo en cada entrenamiento.", 'agresivo': "Tiene contrato. Lo que quiera lo hablamos cuando se acabe.",
          'humilde': "Es normal que lo piense. Le toca al club convencerlo de quedarse.", 'evasivo': "Lo que hablo con él se queda entre los dos."}),
        ("¿No era buen momento para vender a {n} a {a} y hacer caja?",
         {'elogioso': "No todo se mide en dinero. Su calidad nos hace falta.", 'diplomatico': "Valoramos la propuesta y decidimos que vale más aquí.",
          'provocador': "{a} vino con monedas. Así no se llevan a nadie.", 'evasivo': "Las cuentas las hace la oficina. Yo lo pongo en cancha."}),
        ("Tras frenar su pase a {a}, ¿cómo vio a {n} en la práctica?",
         {'motivador': "Metido al cien por ciento. Quiere ser campeón con {club}.", 'humilde': "Hablamos claro y lo entendió. Vamos a arroparlo.",
          'agresivo': "Como tiene que estar: entrenando fuerte y sin caras largas.", 'diplomatico': "Es un profesional y respeta su compromiso."}),
    ],
    'reemplazo': [
        ("Se fue {otro} y llegó {n}. ¿Viene a ocupar su lugar?",
         {'motivador': "Viene a hacer su propia historia. Tiene todo para lograrlo.", 'diplomatico': "Nadie reemplaza a nadie. {otro} dejó huella y {n} dejará la suya.",
          'provocador': "Viene a que nadie se acuerde de {otro}.", 'humilde': "Hay que darle tiempo. {otro} no era cualquiera."}, {'humilde': 'tiempo'}),
        ("{n} llega con la sombra de {otro}. ¿No es mucha presión?",
         {'elogioso': "Tiene calidad de sobra. Por eso lo elegimos a él.", 'humilde': "Sí, y por eso pido paciencia. La presión la cargo yo.",
          'agresivo': "El que no aguante presión, que no juegue en {club}.", 'evasivo': "Pregúnteme en un par de meses."}, {'humilde': 'tiempo'}),
        ("¿Cree que {n} puede dar más de lo que daba {otro}?",
         {'motivador': "Va a romperla aquí, ya lo verán. Tiene todo para brillar.", 'diplomatico': "Son perfiles distintos. Cada uno aporta lo suyo al equipo.",
          'humilde': "Necesita tiempo para adaptarse. Hay que tener paciencia.", 'provocador': "Claro que sí. Por algo hicimos el cambio."}, {'motivador': 'apuesta', 'humilde': 'tiempo'}),
        ("La afición aún recuerda a {otro}. ¿Qué le ofrece {n} de distinto?",
         {'elogioso': "Frescura y mucha clase. Nos va a dar alegrías.", 'motivador': "Hambre nueva. Llega decidido a ganarse a la tribuna.",
          'agresivo': "El pasado no suma puntos. Ahora toca apoyar al que está.", 'ironico': "Para empezar, está aquí y quiere jugar con esta camiseta."}),
    ],
    'salto': [
        ("Con {n}, ¿buscaban un salto de calidad en el puesto de {puesto}?",
         {'elogioso': "Exacto. Es de otro nivel y se va a notar.", 'humilde': "Buscábamos competencia. Lo demás lo dirá la cancha.",
          'provocador': "Los demás clubes deberían tomar nota.", 'diplomatico': "Suma, igual que {otro}. Los dos van a jugar."}, {'elogioso': 'apuesta'}),
        ("{n} parece un escalón por encima de {otro}. ¿Ya es titular?",
         {'elogioso': "Para eso vino. Los buenos juegan.", 'motivador': "El puesto está abierto. Que se lo peleen cada día.",
          'diplomatico': "{otro} se ganó mi respeto. Hay partidos para los dos.", 'agresivo': "Aquí nadie tiene el puesto regalado, y {otro} lo sabe."}),
        ("La llegada de {n} deja dudas sobre el sitio de {otro}. ¿Cómo lo maneja?",
         {'diplomatico': "Hablé con ambos. Un equipo ambicioso necesita dos buenos por puesto.", 'motivador': "Esto hará que {otro} suba su nivel y gane el equipo.",
          'provocador': "El que esté mejor juega; el que se duerma mira desde afuera.", 'humilde': "{n} necesita tiempo para adaptarse. Nadie pierde su sitio hoy."}, {'humilde': 'tiempo'}),
        ("Con {n} en la plantilla, ¿sube el objetivo de {club} esta temporada?",
         {'motivador': "Va a romperla aquí, ya lo verán. Queremos pelear arriba.", 'humilde': "Calma. Un solo nombre no gana partidos sin trabajo diario.",
          'provocador': "Quien nos subestime ahora se va a llevar un susto.", 'diplomatico': "Nos hace más competitivos, pero vamos fecha a fecha."}, {'motivador': 'apuesta'}),
    ],
    'repetido': [
        ("¿Por qué fichar a {n} si ya tenía a {otro} en esa posición?",
         {'motivador': "Porque la competencia nos hace mejores a todos.", 'diplomatico': "La temporada es larga. Los necesito a los dos.",
          'provocador': "Porque {otro} necesitaba que alguien lo despertara.", 'ironico': "Porque me salían baratas las camisetas de ese tamaño."}),
        ("Ya hay {cuantos} jugadores en el puesto de {puesto}. ¿Hacía falta {n}?",
         {'elogioso': "Un jugador así siempre hace falta.", 'humilde': "Puede que me equivoque, pero prefiero que sobre a que falte.",
          'agresivo': "El que no quiera pelear por su sitio puede hablar conmigo.", 'evasivo': "Las cuentas de la plantilla las hago yo."}),
        ("¿No teme que fichar a {n} genere roces con {otro}?",
         {'diplomatico': "Para nada. Los dos son profesionales y saben que jugarán mucho.", 'motivador': "Al contrario: juntos nos hacen más fuertes.",
          'provocador': "Si le molesta competir, entonces trajimos bien a {n}.", 'humilde': "Es un reto gestionarlo, pero confío en el grupo."}),
        ("Con {cuantos} en ese sector, ¿alguno va a quedarse sin minutos?",
         {'motivador': "Habrá rotaciones y el que entrene mejor se ganará la cancha.", 'diplomatico': "Entre liga y copa necesitaremos piernas frescas.",
          'agresivo': "El que baje los brazos irá al banco, se llame como se llame.", 'ironico': "Mejor tener dónde elegir que poner al utilero de titular."}),
    ],
    'joven': [
        ("{n} llega con {edad} años. ¿Es para ahora o para el futuro?",
         {'elogioso': "Tiene un talento enorme. Va a jugar antes de lo que creen.", 'humilde': "Hay que cuidarlo. Vamos paso a paso.",
          'motivador': "La edad no juega. Si entrena bien, va a la cancha.", 'evasivo': "Para cuando esté listo."}, {'humilde': 'tiempo'}),
        ("Apostaron por un chico de {edad} años como {n}. ¿No es arriesgado?",
         {'motivador': "Tiene descaro y hambre. Nos va a sorprender pronto.", 'humilde': "Necesita tiempo para adaptarse. Hay que tener paciencia.",
          'provocador': "Arriesgado es quedarse mirando mientras otros fichan talento.", 'diplomatico': "Creemos en su proyección y lo llevaremos con cabeza."}, {'humilde': 'tiempo'}),
        ("¿Qué le pide a un joven de {edad} años recién llegado a {club}?",
         {'motivador': "Que se atreva a encarar y disfrute cada pelota.", 'humilde': "Que escuche a los grandes y crezca paso a paso.",
          'agresivo': "Que corra el doble que los demás. Aquí no se regala nada.", 'elogioso': "Que muestre el talento que ya nos enamoró."}, {'humilde': 'tiempo'}),
        ("¿Lo vamos a ver titular pronto a {n} o irá entrando de a poco?",
         {'elogioso': "Tiene calidad para jugar ya mismo sin pedir permiso.", 'diplomatico': "Irá sumando minutos según lo que pida cada partido.",
          'ironico': "Si le dan permiso sus papás, el domingo concentra.", 'evasivo': "La alineación la doy una hora antes del partido."}),
    ],
    'veterano': [
        ("{n} ya tiene {edad} años. ¿No es tarde para ficharlo?",
         {'elogioso': "Sabe más de fútbol que todos nosotros juntos.", 'diplomatico': "Aporta experiencia, y al vestuario le hacía falta.",
          'ironico': "Tranquilo, le compramos un bastón con el escudo.", 'humilde': "Es un riesgo y lo asumo. Creo que nos va a ayudar."}),
        ("¿Qué le aporta {n} con {edad} años a un plantel como el suyo?",
         {'motivador': "Oficio y jerarquía. En los partidos bravos vale oro.", 'diplomatico': "Ordena a los chicos y lee el juego antes que nadie.",
          'provocador': "Con {edad} años juega mejor que la mitad de la liga.", 'humilde': "Dosificaremos sus minutos, pero su cabeza nos suma mucho."}),
        ("Muchos dudan del físico de {n} a sus {edad} años. ¿Qué les dice?",
         {'motivador': "Que lo miren entrenar. Está como un pibe de veinte.", 'ironico': "Mientras el balón corra más rápido que él, estamos bien.",
          'agresivo': "Que hablen cuando lo vean en cancha y no por la cédula.", 'diplomatico': "Lo cuidaremos bien para que llegue entero a lo importante."}),
        ("¿Trajo a {n} para ser titular o más bien para el vestuario?",
         {'elogioso': "Vino a jugar y a marcar diferencias desde el primer día.", 'diplomatico': "Para las dos cosas: ayuda adentro y afuera de la cancha.",
          'humilde': "Necesita tiempo para adaptarse al ritmo, pero nos servirá mucho.", 'evasivo': "El campo dirá cuánto juega."}, {'humilde': 'tiempo'}),
    ],
    'caro': [
        ("Pagaron {monto} por {n}. ¿Los vale?",
         {'elogioso': "Los vale. Y dentro de un año parecerá barato.", 'humilde': "Es mucho dinero. Nos toca demostrarlo en la cancha.",
          'provocador': "Hay clubes que miran precios. Nosotros miramos jugadores.", 'diplomatico': "La directiva hizo un gran esfuerzo y lo agradezco."}),
        ("Con una inversión de {monto}, ¿qué le exige a {n}?",
         {'motivador': "Va a ser una figura esta temporada, anótelo.", 'humilde': "No le pongo cifras. Necesita tiempo para adaptarse con calma.",
          'diplomatico': "Solo le pido trabajo y compromiso con el grupo.", 'agresivo': "Le exijo lo mismo que a todos: dejar el alma cada fecha."}, {'motivador': 'apuesta', 'humilde': 'tiempo'}),
        ("¿No pesa demasiado la etiqueta de {monto} sobre la espalda de {n}?",
         {'elogioso': "Los cracks conviven con eso y responden con fútbol.", 'humilde': "Algo pesa, por eso pido paciencia en sus primeros partidos.",
          'provocador': "La etiqueta le pesa a los rivales cuando lo ven venir.", 'ironico': "Por suerte no juega con la factura colgada del cuello."}, {'humilde': 'tiempo'}),
        ("La afición espera milagros tras pagar {monto} por {n}. ¿Qué les dice?",
         {'motivador': "Que se ilusionen: va a romperla aquí, ya lo verán.", 'diplomatico': "Que lo apoyen y verán por qué el club apostó por él.",
          'agresivo': "Que miren el juego y no el recibo del banco.", 'evasivo': "El precio ya se pagó. Ahora toca jugar."}, {'motivador': 'apuesta'}),
    ],
    'llega': [
        ("¿Qué le vio a {n} para traerlo de {de}?",
         {'elogioso': "Calidad y carácter. Lo seguíamos hace tiempo.", 'motivador': "Hambre. Es justo lo que busco en un jugador.",
          'diplomatico': "Que encaja con el grupo. Gracias a {de} por las facilidades.", 'evasivo': "Mírenlo jugar y me cuentan."}),
        ("{n} es cara nueva en {club}. ¿Qué le pide?",
         {'motivador': "Que disfrute y que se atreva. Confío en él.", 'humilde': "Que se adapte con calma. Los primeros meses cuestan.",
          'agresivo': "Que corra desde el primer día. Aquí no se viene de paseo.", 'evasivo': "Lo mismo que a todos."}, {'humilde': 'tiempo'}),
        ("¿Qué le promete a la gente con la llegada de {n}?",
         {'motivador': "Va a ser una figura esta temporada, anótelo.", 'humilde': "Trabajo serio. Necesita tiempo para adaptarse al equipo.",
          'diplomatico': "Un refuerzo pensado para equilibrar al plantel.", 'provocador': "Que se prepare la liga porque {n} viene con todo."}, {'motivador': 'apuesta', 'humilde': 'tiempo'}),
        ("¿Encaja {n} rápido en su idea o cambiará algo por él?",
         {'elogioso': "Los buenos se entienden rápido. Nos va a hacer mejores.", 'humilde': "Vamos paso a paso, sin apurar su adaptación.",
          'agresivo': "Aquí el jugador se adapta a {club}, nunca al revés.", 'ironico': "Si sabe dar un pase a un compañero, ya encaja."}, {'humilde': 'tiempo'}),
    ],
    'se_va_figura': [
        ("¿Por qué dejó ir a {n}? Era de lo mejor que tenía.",
         {'humilde': "Duele. No lo quería perder, pero la oferta era muy buena.", 'diplomatico': "Le deseamos lo mejor. Fue una decisión del club y del jugador.",
          'provocador': "Nadie es más grande que {club}. Ni él.", 'motivador': "Porque confío en los que se quedan. Ahora les toca a ellos."}),
        ("La gente no entiende la salida de {n}. ¿Qué les dice?",
         {'humilde': "Que los entiendo. A mí también me costó.", 'motivador': "Que este grupo los va a volver a ilusionar.",
          'agresivo': "Que alienten y me dejen trabajar a mí.", 'evasivo': "Que el mercado es así."}),
        ("Sin {n}, ¿pierde {club} su principal arma en la cancha?",
         {'motivador': "Nuestro arma siempre fue el equipo, nunca un solo nombre.", 'humilde': "Perdemos calidad, es obvio, y toca compensarlo con trabajo.",
          'provocador': "Ya verán cómo seguimos ganando sin llorar por nadie.", 'diplomatico': "Cambiarán algunas cosas, pero el proyecto sigue firme."}),
        ("¿Fue decisión suya vender a {n} o de la directiva?",
         {'diplomatico': "Las decisiones aquí se toman en conjunto pensando en el club.", 'agresivo': "Yo pido jugadores; otros deciden cuándo vender.",
          'humilde': "Nos sentamos todos y aceptamos que era imposible retenerlo.", 'evasivo': "Eso queda puertas adentro."}),
    ],
    'sin_relevo': [
        ("Se fue {n} y no llegó nadie para su puesto. ¿Se quedó corto?",
         {'motivador': "Tengo gente en casa lista para dar el paso.", 'humilde': "Sí, nos falta uno. Lo estamos buscando.",
          'agresivo': "Pregúntele a quien firma los cheques.", 'evasivo': "Todavía no hay nada que contar."}),
        ("Sin relevo para {n}, ¿qué pasa si hay una lesión en ese puesto?",
         {'motivador': "Este plantel tiene polivalencia y carácter para responder.", 'humilde': "Es mi mayor preocupación, no lo voy a ocultar.",
          'agresivo': "Ya avisé arriba lo que faltaba. Ahora me arreglo como puedo.", 'diplomatico': "Confiamos en los chicos de casa mientras evaluamos opciones."}),
        ("¿Por qué no cerraron un reemplazo antes de soltar a {n}?",
         {'humilde': "Se cayó una opción a última hora. Toca asumirlo.", 'diplomatico': "No quisimos fichar apurados y equivocarnos.",
          'provocador': "Porque con lo que tengo me alcanza para competir igual.", 'evasivo': "Ya pasó. Me enfoco en el próximo partido."}),
        ("¿Va a improvisar a alguien en el lugar que dejó {n}?",
         {'motivador': "Más que improvisar, vamos a descubrir soluciones en casa.", 'humilde': "Tendremos que ajustar el dibujo mientras tanto.",
          'ironico': "Si hace falta me pongo los guayos yo mismo.", 'diplomatico': "Trabajamos variantes toda la semana para cubrirlo."}),
    ],
    'al_rival': [
        ("{n} se fue a {a}, un rival de la misma liga. ¿No lo refuerza demasiado?",
         {'provocador': "Que lo disfruten. Cuando nos crucemos veremos quién ganó.", 'humilde': "Es un riesgo, sí. Pagaron lo que pedíamos.",
          'elogioso': "Se llevan a un gran profesional. Lo vamos a sufrir.", 'diplomatico': "El club decidió lo mejor para todos."}),
        ("Vender a {n} a {a} dolió en la tribuna. ¿No había otro comprador?",
         {'humilde': "Fue la única oferta seria sobre la mesa. No fue fácil.", 'diplomatico': "Respetamos el deseo del jugador y las cuentas del club.",
          'agresivo': "Aquí se toman decisiones serias, no por capricho.", 'evasivo': "No voy a repasar ofertas que no existen."}),
        ("¿Le preocupa que {n} conozca todos sus secretos ahora que está en {a}?",
         {'provocador': "Aunque sepa todo, igual tendrán que pararnos en la cancha.", 'ironico': "Mientras no se lleve la pizarra debajo del brazo, tranquilo.",
          'diplomatico': "El fútbol hoy se estudia todo. Eso no decide un partido.", 'humilde': "Conoce bien cómo jugamos; nos tocará sorprender."}),
        ("¿Cómo lo recibirán cuando vuelva con la camiseta de {a}?",
         {'elogioso': "Con respeto por lo que dio aquí. Después, a ganarle.", 'provocador': "Como a un rival más. En la cancha no hay amigos.",
          'diplomatico': "Cada quien hace su camino. Nosotros pensamos en {club}.", 'evasivo': "Falta para eso. Ya se verá ese día."}),
    ],
    'se_va': [
        ("¿Qué pasó con {n}? ¿Por qué salió del club?",
         {'diplomatico': "Buscaba más minutos y lo ayudamos. Todo en buenos términos.", 'humilde': "No le pude dar el lugar que merecía.",
          'provocador': "El que no suma, resta.", 'evasivo': "Ya es pasado. Hablemos del partido."}),
        ("¿Fue un problema deportivo o personal la salida de {n}?",
         {'diplomatico': "Puramente deportivo. Le deseamos suerte donde vaya.", 'humilde': "Decisiones técnicas difíciles que tocan en este oficio.",
          'agresivo': "Aquí solo siguen los que entrenan al límite cada día.", 'evasivo': "Capítulo cerrado. Siguiente pregunta."}),
        ("¿Se arrepentirá {club} de haber dejado salir a {n}?",
         {'motivador': "Confío plenamente en el grupo que elegí quedarme.", 'humilde': "En el fútbol nunca se sabe, pero hoy era lo mejor.",
          'provocador': "Ni un segundo. Miramos hacia adelante.", 'diplomatico': "Creemos que fue bueno para las dos partes."}),
        ("¿Cómo tomó el vestuario la marcha de {n}?",
         {'motivador': "Unido y enfocado. Los compañeros le desearon lo mejor.", 'humilde': "Siempre da pena despedir a un amigo, pero toca seguir.",
          'agresivo': "El vestuario sabe que esto es fútbol profesional.", 'diplomatico': "Con normalidad. Son ciclos que se cierran."}),
    ],
    'gratis': [
        ("{n} se fue libre y el club no recibió nada. ¿Fue un error?",
         {'humilde': "Sí. Debimos renovarlo a tiempo.", 'diplomatico': "Se buscó un acuerdo y no se pudo. Pasa en todos los clubes.",
          'agresivo': "Error es pagarle a alguien que no quiere estar.", 'evasivo': "De contratos habla la oficina."}),
        ("Perder a {n} sin un peso duele en las cuentas. ¿Quién falló?",
         {'humilde': "Todos tenemos parte de culpa cuando pasa algo así.", 'diplomatico': "No busco culpables. Aprendemos y seguimos.",
          'agresivo': "Pregúntele a quienes dejaron vencer el contrato.", 'evasivo': "Yo preparo partidos, no firmo renovaciones."}),
        ("¿Intentó convencer a {n} antes de que se fuera libre?",
         {'humilde': "Hablé varias veces con él, pero ya había decidido irse.", 'motivador': "Sí, pero los que se quedan tienen el doble de ganas.",
          'provocador': "A nadie se le ruega para defender el escudo de {club}.", 'diplomatico': "Se hizo lo posible dentro de lo razonable."}),
        ("¿Teme que pase lo mismo con otros contratos tras lo de {n}?",
         {'diplomatico': "La directiva ya está encima del resto de renovaciones.", 'humilde': "Ojalá hayamos aprendido la lección para que no se repita.",
          'agresivo': "El que no quiera renovar a tiempo ya sabe dónde está la puerta.", 'evasivo': "Cada caso es distinto. No me adelanto."}),
    ],
    'muchos': [
        ("Ya van {cuantos} caras nuevas. ¿No son demasiados cambios?",
         {'motivador': "Vinieron a competir. Se van a entender rápido.", 'humilde': "Es un riesgo. Hay que armar el grupo de nuevo.",
          'provocador': "Demasiados para los rivales, puede ser.", 'ironico': "Por eso les puse el nombre en la espalda."}),
        ("Con {cuantos} fichajes, ¿cuánto tardará {club} en funcionar como equipo?",
         {'motivador': "Menos de lo que piensan. El grupo tiene hambre y calidad.", 'humilde': "Necesitamos tiempo y paciencia para ensamblar piezas.",
          'agresivo': "No hay excusas de adaptación: hay que ganar desde ya.", 'diplomatico': "Cada semana se verán más sueltos en la cancha."}),
        ("¿Por qué revolucionar tanto el vestuario con {cuantos} altas?",
         {'motivador': "Queríamos aire fresco y subir el techo del equipo.", 'diplomatico': "Había puestos por cubrir y la directiva respondió bien.",
          'provocador': "Porque conformarse con lo mismo es de equipos chicos.", 'humilde': "Quizá fueron muchos, pero hacía falta renovar energías."}),
        ("¿No pierde identidad {club} metiendo {cuantos} nuevos de golpe?",
         {'motivador': "La identidad la da el escudo y la entrega. Eso está intacto.", 'diplomatico': "Los referentes siguen aquí para marcar el camino.",
          'ironico': "Tranquilo, la camiseta sigue siendo del mismo color.", 'agresivo': "La única identidad que importa aquí es ganar."}),
    ],
    'sin_fichar': [
        ("Cerró el mercado y {club} no fichó a nadie. ¿Por qué?",
         {'motivador': "Porque creo en los que tengo. No cambio a ninguno.", 'humilde': "Lo intentamos y no se pudo. Toca trabajar con lo que hay.",
          'agresivo': "Pregúntele a la directiva. Yo pedí refuerzos.", 'diplomatico': "Preferimos no gastar por gastar. El club está sano."}),
        ("Los demás se reforzaron y ustedes no. ¿No le preocupa?",
         {'motivador': "Me preocuparía no tener a este grupo.", 'provocador': "Que gasten ellos. Nosotros jugamos.",
          'humilde': "Un poco, sí. Las lesiones nos pueden complicar.", 'evasivo': "El mercado ya pasó."}),
        ("¿Se siente respaldado tras cerrar el mercado sin un solo fichaje?",
         {'diplomatico': "Sí. Conozco los números del club y remamos juntos.", 'agresivo': "Respaldado me sentiría con las caras nuevas que pedí.",
          'motivador': "Mi mayor respaldo son estos jugadores que se matan entrenando.", 'humilde': "Me habría gustado sumar algo, pero no pongo excusas."}),
        ("¿Alcanza esta plantilla para toda la temporada sin refuerzos?",
         {'motivador': "Alcanza y sobra. Este grupo tiene fútbol de sobra.", 'humilde': "Vamos justos, así que habrá que cuidar a cada jugador.",
          'provocador': "Les vamos a pelear a los millones con pura cancha.", 'evasivo': "Las notas se ponen al final del año."}),
    ],
    'sin_moverse': [
        ("El mercado está abierto y {club} no se mueve. ¿Van a llegar refuerzos?",
         {'motivador': "El mejor refuerzo es que este grupo siga junto.", 'humilde': "Buscamos, pero no es fácil. Ojalá llegue alguien.",
          'agresivo': "Llevo semanas pidiéndolos. No depende de mí.", 'evasivo': "Si llega alguien, se van a enterar."}),
        ("La afición se impacienta porque no anuncian fichajes. ¿Qué les dice?",
         {'diplomatico': "Que tengan calma. Preferimos acertar a correr.", 'motivador': "Que confíen en los que ya defienden este escudo.",
          'humilde': "Entiendo los nervios; ojalá pronto demos una buena noticia.", 'agresivo': "Que miren hacia la oficina, no hacia el banco técnico."}),
        ("¿Tienen nombres avanzados o se quedarán con lo que hay?",
         {'diplomatico': "Se estudian opciones con seriedad y sin ruido.", 'humilde': "Hay ideas, pero el mercado está duro para nosotros.",
          'ironico': "Tenemos varios nombres anotados en una servilleta, tranquilos.", 'evasivo': "Cuando haya firma, hablamos."}),
        ("¿Falta presupuesto en {club} o no ve nada que mejore al plantel?",
         {'motivador': "Tengo un gran equipo; mejorar esto no es fácil.", 'diplomatico': "Cuidamos la economía del club y solo traeremos algo seguro.",
          'agresivo': "Falta decisión arriba. Yo ya entregué mi lista hace rato.", 'humilde': "No sobra el dinero y hay que elegir con lupa."}),
    ],

    # ── Temas nuevos: qué pasó DESPUÉS de cada pase (3 preguntas × 4 respuestas) ──
    'pase_debut': [
        ("Por fin debutó {n} con {club}. ¿Qué le pareció su estreno?",
         {'elogioso': "Me encantó. Mostró personalidad desde la primera pelota.", 'humilde': "Buen inicio, pero necesita tiempo para adaptarse del todo.",
          'motivador': "Se soltó rápido. Va a romperla aquí, ya lo verán.", 'agresivo': "Cumplió, aunque le voy a pedir el doble cada semana."}, {'motivador': 'apuesta', 'humilde': 'tiempo'}),
        ("Después del estreno de {n}, ¿lo ve ya listo para ser fijo?",
         {'elogioso': "Sin duda. Tiene clase de sobra para jugar siempre.", 'diplomatico': "Irá sumando ritmo poco a poco, sin quemar etapas.",
          'humilde': "Vamos paso a paso. Es apenas su primer partido.", 'provocador': "Los rivales ya vieron lo que se les viene encima."}, {'humilde': 'tiempo', 'diplomatico': 'tiempo'}),
        ("La tribuna aplaudió el debut de {n}. ¿Cumplió lo que esperaba?",
         {'motivador': "Con creces. Va a ser una figura esta temporada, anótelo.", 'diplomatico': "Hizo lo que le pedimos y ayudó al equipo.",
          'ironico': "Si no se enredaba con los cordones ya era ganancia, y jugó bien.", 'evasivo': "Es solo un partido. Seguimos trabajando."}, {'motivador': 'apuesta'}),
    ],
    'pase_primer_gol': [
        ("{n} marcó su primer gol con {club}. ¿Se sacó un peso de encima?",
         {'elogioso': "Totalmente. Es el primero de muchísimos con esta camiseta.", 'motivador': "Ahora que abrió la lata, no lo para nadie.",
          'humilde': "Le viene genial para ganar confianza. Seguimos con calma.", 'ironico': "Ya era hora de que conociera la red de este estadio."}),
        ("Llegó el estreno goleador de {n} en {club}. ¿Cómo lo vio?",
         {'elogioso': "Con una calidad tremenda. Para eso lo trajimos.", 'diplomatico': "Muy contento por él y por el trabajo colectivo.",
          'provocador': "Para los que dudaban del fichaje, ahí tienen el primero.", 'evasivo': "Es su trabajo. A pensar en el próximo partido."}),
        ("¿Cambia algo para {n} haber anotado su primer tanto tan pronto?",
         {'motivador': "Lo llena de fe. Va a romperla aquí, ya lo verán.", 'humilde': "Ayuda mucho, pero hay que mantener los pies en el suelo.",
          'agresivo': "Que no se relaje por un gol; aquí se pide constancia.", 'diplomatico': "Le da tranquilidad para seguir creciendo con el grupo."}),
    ],
    'pase_doblete': [
        ("{n} se despachó con {cuantos} goles. ¿Ya justifica su fichaje?",
         {'elogioso': "Lo justifica de sobra. Fue una exhibición total.", 'provocador': "Y eso que algunos decían que nos equivocamos al traerlo.",
          'humilde': "Gran noche, pero esto se mide a lo largo de todo el año.", 'diplomatico': "Brilló él porque todo el equipo jugó para acompañarlo."}),
        ("Noche soñada de {n} con {cuantos} tantos. ¿Le sorprendió?",
         {'motivador': "Para nada. Sabíamos que venía a ser figura en {club}.", 'elogioso': "Es un animal del área. Hay que disfrutarlo.",
          'ironico': "Le dije que hiciera uno y se pasó de obediente.", 'agresivo': "A mí no me conforma un partido: quiero esto cada domingo."}),
        ("Tras ese festival de {n}, ¿ya es intocable en su once?",
         {'elogioso': "Jugando así se pone solo en la alineación.", 'diplomatico': "Todos ayudan; él se ganó el aplauso y seguirá compitiendo.",
          'motivador': "Le da una inyección enorme a todo el vestuario.", 'evasivo': "El once del próximo juego lo decido en la semana."}),
    ],
    'pase_sequia': [
        ("{n} suma {cuantos} partidos sin marcar con {club}. ¿Le preocupa?",
         {'motivador': "Para nada. Cuando entre el primero vendrán diez seguidos.", 'humilde': "Claro que inquieta, pero necesita tiempo para adaptarse.",
          'agresivo': "Un delantero vive del gol y él sabe que tiene que despertar.", 'evasivo': "Mientras trabaje para el equipo, no miro la cuenta."}, {'motivador': 'apuesta', 'humilde': 'tiempo'}),
        ("La afición empieza a impacientarse con la sequía de {n}. ¿Seguirá de titular?",
         {'elogioso': "Tiene toda mi confianza. Hace un trabajo enorme aunque no marque.", 'humilde': "Pido paciencia: los delanteros pasan por estas rachas.",
          'provocador': "El puesto no es eterno; el que meta goles juega.", 'diplomatico': "Evaluaremos cómo llega cada semana pensando en el equipo."}, {'humilde': 'tiempo'}),
        ("Trajeron a {n} por {monto} para hacer goles y lleva {cuantos} fechas en cero.",
         {'motivador': "Se cansará de hacer goles, confíe. Es cuestión de días.", 'humilde': "Asumo que nos falta afinar cómo le llega la pelota.",
          'agresivo': "Es momento de apretar los dientes y romper la racha ya.", 'ironico': "Está guardando todos los goles para las finales."}, {'motivador': 'apuesta'}),
    ],
    'pase_revalorizado': [
        ("{n} ya vale {monto}, mucho más de lo que pagaron. ¿Gran acierto?",
         {'elogioso': "Todo mérito suyo. Está jugando a un nivel espectacular.", 'diplomatico': "Un acierto de todo el club, desde ojeadores hasta el vestuario.",
          'provocador': "Cuando fichamos bien nadie pide perdón, pero ahí están los números.", 'humilde': "Nos alegra, pero lo importante es lo que da en la cancha."}),
        ("Con {n} disparado hasta {monto}, ¿teme que vengan a llevárselo?",
         {'motivador': "Está feliz en {club} y quiere ganar títulos aquí.", 'provocador': "Que miren de lejos. No está en venta ni por el doble.",
          'diplomatico': "Tiene contrato y estamos tranquilos. Disfrutémoslo.", 'evasivo': "No hablo de ventas cuando estamos compitiendo."}),
        ("El mercado tasa hoy a {n} en {monto}. ¿Esperaba esta explosión?",
         {'elogioso': "Sí, por eso insistimos tanto en traerlo.", 'humilde': "Superó incluso nuestras cuentas. Se lo ganó entrenando.",
          'ironico': "Si sigue así vamos a tener que cobrar entrada a los entrenos.", 'diplomatico': "El equipo potencia a los jugadores y él supo aprovecharlo."}),
    ],
    'pase_devaluado': [
        ("{n} cayó a {monto}, por debajo de lo que costó. ¿Mal negocio?",
         {'motivador': "El valor sube y baja. Confío en que va a dar vuelta esto.", 'humilde': "No salió como esperábamos hasta ahora y toca trabajar más.",
          'agresivo': "Tiene que demostrar en la cancha por qué el club pagó eso.", 'diplomatico': "Las cuentas se hacen al final, no a mitad de camino."}),
        ("El precio de {n} se desplomó a {monto}. ¿Se arrepiente del fichaje?",
         {'elogioso': "Jamás. Tiene calidad y volverá a su mejor versión.", 'humilde': "Hoy los números no ayudan, pero asumimos el reto juntos.",
          'provocador': "Los mercados cambian cada mes. Nosotros confiamos en el fútbol.", 'evasivo': "A mí me importan los puntos, no las tasaciones."}),
        ("¿Cómo recupera la mejor versión de {n} tras esta caída de nivel?",
         {'motivador': "Con respaldo y minutos cuando esté listo. Lo vamos a levantar.", 'humilde': "Revisando en qué podemos ayudarle para que se sienta cómodo.",
          'agresivo': "Entrenando más fuerte que nadie. Nadie regala nada aquí.", 'diplomatico': "Con paciencia y trabajo diario en el campo."}),
    ],
    'pase_suplente': [
        ("{n} lleva {cuantos} partidos seguidos en el banco. ¿No cuenta con él?",
         {'diplomatico': "Cuento con todos. Ahora están jugando otros que rinden bien.", 'humilde': "Necesita tiempo para adaptarse al ritmo que pedimos.",
          'agresivo': "El que quiera jugar tiene que ganárselo en los entrenamientos.", 'evasivo': "Solo pueden entrar once. No hay más misterio."}, {'humilde': 'tiempo'}),
        ("Pagaron {monto} por {n} y apenas pisa el césped. ¿Fue un capricho?",
         {'motivador': "Para nada. Su momento va a llegar y será importante.", 'humilde': "Quizá tardó más en encajar, pero nos va a servir mucho.",
          'provocador': "Yo pongo al que me hace ganar, no al que costó más caro.", 'diplomatico': "La temporada es larga y tendrá sus oportunidades."}),
        ("¿Ha hablado con {n} tras {cuantos} fechas sin sumar minutos?",
         {'motivador': "Sí, está entrenando bien y pronto volverá al equipo.", 'diplomatico': "Hablo con todos con respeto. Sabe qué debe mejorar.",
          'agresivo': "No tengo que dar explicaciones por cada suplencia.", 'ironico': "Sí, le pregunté si el asiento del banco estaba cómodo."}),
    ],
    'pase_lesion': [
        ("{n} se lesionó apenas llegar a {club}. ¿Mala suerte o mala preparación?",
         {'humilde': "Pura mala suerte. Duele mucho perderlo tan rápido.", 'diplomatico': "Son cosas del fútbol. El cuerpo médico ya lo está cuidando.",
          'agresivo': "El calendario no perdona a nadie y así caen los jugadores.", 'evasivo': "Ahora solo importa que se recupere bien."}),
        ("Con {n} fuera {cuantos} días recién fichado, ¿cómo cubre su baja?",
         {'motivador': "Este grupo siempre responde. Los que están darán un paso al frente.", 'humilde': "Nos golpea el plan, pero confío en los compañeros.",
          'diplomatico': "Buscaremos soluciones dentro del plantel sin apurar su vuelta.", 'provocador': "Ninguna baja nos va a sacar de la pelea."}),
        ("¿Cómo está de ánimo {n} tras caer lesionado al aterrizar en {club}?",
         {'elogioso': "Con ganas de volver pronto. Es un profesional ejemplar.", 'motivador': "El vestuario lo arropa y volverá más fuerte que nunca.",
          'humilde': "Golpeado, como es lógico. Le damos todo nuestro apoyo.", 'evasivo': "Centrado en su recuperación, nada más."}),
    ],
    'pase_contra_ex': [
        ("{n} se enfrenta a su ex club, {de}. ¿Lo ve con ganas extra?",
         {'motivador': "Está enchufadísimo. Estos partidos sacan lo mejor de uno.", 'diplomatico': "Respeta mucho a {de}, pero hoy defiende nuestros colores.",
          'provocador': "Ojalá les recuerde lo que dejaron escapar.", 'evasivo': "Para nosotros son tres puntos más."}),
        ("Se viene el reencuentro de {n} con {de}. ¿Teme que le pesen los nervios?",
         {'elogioso': "Tiene experiencia y cabeza fría. Va a hacer un partidazo.", 'humilde': "Es un día especial para él y trataremos de quitarle presión.",
          'agresivo': "En la cancha no hay recuerdos, hay que salir a ganar.", 'diplomatico': "Es un profesional y sabrá separar el cariño del partido."}),
        ("En {de} todos hablan del regreso de {n}. ¿Qué consejo le dio?",
         {'motivador': "Que juegue libre y disfrute. Nosotros estamos con él.", 'diplomatico': "Que haga su partido de siempre sin engancharse con nada.",
          'ironico': "Que no se equivoque de vestuario al entrar al estadio.", 'provocador': "Que hable en la cancha y cierre el debate."}),
    ],
    'pase_gol_ex': [
        ("Ley del ex: {n} le marcó a {de}. ¿Se celebró doble en el vestuario?",
         {'elogioso': "Fue un golazo de un crack. Apareció justo cuando tocaba.", 'diplomatico': "Un gol importante para el equipo, con todo respeto a {de}.",
          'provocador': "El fútbol siempre tiene memoria y hoy le dio la razón.", 'ironico': "Por algo dicen que esa ley nunca falla."}),
        ("{n} no perdonó a su antiguo club, {de}. ¿Qué le dice de su partido?",
         {'motivador': "Mostró carácter y compromiso total con esta camiseta.", 'humilde': "Trabajó mucho para el grupo y tuvo su premio.",
          'agresivo': "Hizo lo que tenía que hacer: competir sin mirar el escudo rival.", 'evasivo': "Valió igual que cualquier otro gol."}),
        ("En {de} todavía mastican el gol de {n}. ¿Lo vio especialmente motivado?",
         {'elogioso': "Estuvo brillante toda la tarde. Es un lujo tenerlo.", 'diplomatico': "Entró concentrado como siempre, sin nada personal.",
          'provocador': "Cuando un jugador se va así, después pasan estas cosas.", 'evasivo': "Lo que pase en {de} no es asunto mío."}),
    ],
    'pase_vendido_brilla': [
        ("Vendieron a {n} a {a} y la está rompiendo. ¿Se arrepiente?",
         {'humilde': "Me alegro por él; a veces duele verlo brillar lejos.", 'diplomatico': "Aquí cerró un ciclo y allá encontró su sitio. Bien por él.",
          'provocador': "Que brille donde quiera. Yo estoy feliz con los míos.", 'evasivo': "Solo hablo de jugadores de {club}."}),
        ("La afición mira los números de {n} en {a} y protesta. ¿Qué les dice?",
         {'motivador': "Que confíen en los que defienden hoy este escudo.", 'humilde': "Entiendo la nostalgia, pero la venta fue necesaria.",
          'agresivo': "Fácil hablar con el diario del lunes. El pasado no juega.", 'diplomatico': "Tomamos la mejor decisión posible en ese momento."}),
        ("En {a} dicen que {n} les salió barato por {monto}. ¿Lo malvendieron?",
         {'diplomatico': "Se vendió al precio de ese momento y las cuentas quedaron bien.", 'humilde': "Visto hoy quizá pudimos pedir más, pero ya está hecho.",
          'provocador': "Si tan contentos están, que nos manden un ramo de flores.", 'evasivo': "No miro hacia atrás. Tengo un partido que preparar."}),
    ],
    'pase_vendido_fracasa': [
        ("{n} no arranca en {a} tras salir de {club}. ¿Acertaron al venderlo?",
         {'diplomatico': "Le deseo lo mejor, adaptarse a otro club nunca es fácil.", 'provocador': "El tiempo terminó dando la razón a nuestra decisión.",
          'humilde': "No me alegro del mal momento de nadie. Ojalá levante.", 'evasivo': "No opino de jugadores de otros equipos."}),
        ("Muchos criticaron la venta de {n}, pero en {a} sufre. ¿Se siente reivindicado?",
         {'diplomatico': "Nosotros decidimos por el bien de {club}, no para ganar debates.", 'ironico': "Al final resulta que algo sabemos de esto.",
          'humilde': "Es un gran chico y seguro recuperará su nivel pronto.", 'motivador': "Lo único que me importa es que nuestro plantel sigue fuerte."}),
        ("¿Le sorprende que {n} esté pasando tantos apuros lejos de {club}?",
         {'motivador': "Aquí tenía un grupo que lo potenciaba muchísimo.", 'diplomatico': "Cada vestuario es un mundo. Hay que darle tiempo allá.",
          'provocador': "Fuera de {club} hace más frío de lo que parece.", 'evasivo': "Bastante tengo con lo nuestro como para mirar a {a}."}),
    ],
    'pase_reemplazo_rinde': [
        ("{n} está haciendo olvidar a {otro} en {club}. ¿Cambio redondo?",
         {'elogioso': "Está jugando de maravilla. Acertamos de lleno con él.", 'diplomatico': "{otro} dio mucho y {n} ahora escribe su propia página.",
          'provocador': "Y decían que era imposible llenar ese hueco.", 'motivador': "Nos dio un salto enorme y contagia a todo el vestuario."}),
        ("La hinchada ya corea a {n} y nadie extraña a {otro}. ¿Qué opina?",
         {'elogioso': "Se lo ganó con fútbol y entrega desde el primer día.", 'humilde': "Le agradecemos a {otro} y celebramos el gran nivel de {n}.",
          'motivador': "Este grupo demuestra que siempre mira hacia adelante.", 'ironico': "Qué rápido cambia la memoria cuando entra la pelota."}),
        ("¿Esperaba que {n} respondiera tan bien en el puesto de {otro}?",
         {'elogioso': "Lo seguimos mucho y sabíamos de lo que era capaz.", 'diplomatico': "El mérito es suyo y de sus compañeros que lo integraron rápido.",
          'provocador': "Quien sabe mirar fútbol no se sorprende.", 'evasivo': "Que siga así, que la temporada aún no termina."}),
    ],
    'pase_reemplazo_falla': [
        ("{n} no cubre el hueco que dejó {otro}. ¿Se equivocaron en el relevo?",
         {'motivador': "No nos equivocamos. Confío en él y va a terminar rindiendo.", 'humilde': "Todavía está lejos de lo que esperamos y debemos ayudarle.",
          'agresivo': "Tiene que dar un paso al frente ya mismo, sin excusas.", 'diplomatico': "Las comparaciones con {otro} no ayudan. Seguimos trabajando."}),
        ("La tribuna extraña a {otro} cada vez que falla {n}. ¿Cómo lo protege?",
         {'elogioso': "Dándole respaldo: tiene calidad y lo va a demostrar.", 'humilde': "Asumo la presión yo. Necesita tranquilidad para soltarse.",
          'agresivo': "El que juega en {club} tiene que responder bajo silbidos o aplausos.", 'evasivo': "No miro encuestas de la tribuna."}),
        ("Tras gastar {monto} en {n} para relevar a {otro}, ¿agotó su paciencia?",
         {'motivador': "De ninguna manera. Lo vamos a recuperar entre todos.", 'humilde': "Es momento de corregir cosas, empezando por mí.",
          'provocador': "Quien no rinda cede el sitio, haya costado lo que haya costado.", 'diplomatico': "Haremos balance al final del campeonato."}),
    ],
    'pase_balance_mitad': [
        ("A mitad de curso, ¿qué nota le pone al mercado de {club} tras invertir {monto}?",
         {'motivador': "Muy buena. El grupo creció y lo mejor todavía viene.", 'humilde': "Aprobado justo. Todavía debemos mejorar.",
          'diplomatico': "La directiva y el cuerpo técnico hicimos un trabajo serio.", 'evasivo': "Las notas se ponen en la última fecha."}),
        ("Con media temporada jugada, ¿acertó {club} en el mercado?",
         {'motivador': "Sí, ganamos competitividad y hambre.", 'humilde': "Hubo aciertos y cosas que todavía debemos mejorar.",
          'provocador': "Mire la cancha y compare con los que gastaron el doble.", 'diplomatico': "Estamos satisfechos y atentos a lo que falte mejorar."}),
        ("¿Le pediría algo más a su plantel para la segunda vuelta?",
         {'motivador': "Que mantengan esta ilusión y sigan tirando del carro.", 'agresivo': "Más regularidad. Quiero a todos al cien por ciento.",
          'humilde': "Solo que sigan adaptándose y ayudando al equipo.", 'ironico': "Si pueden hacer tres goles por partido, mejor."}),
    ],
    'pase_balance_cierre': [
        ("Cierra la temporada tras invertir {monto} en el mercado. ¿Balance positivo?",
         {'motivador': "Sí, este plantel dio la cara y sentó bases muy sólidas.", 'humilde': "Hubo luces y sombras; nos toca aprender para el próximo año.",
          'diplomatico': "Agradezco el esfuerzo del club y el compromiso del vestuario.", 'evasivo': "Ya habrá tiempo de hacer informes puertas adentro."}),
        ("Visto el año entero, ¿valieron la pena los {monto} invertidos?",
         {'motivador': "Cada peso. Este grupo compitió hasta el final.", 'humilde': "Hay cosas que hicimos bien y otras que debemos mejorar.",
          'provocador': "Los números y el fútbol hablan solos. Acertamos.", 'agresivo': "No todos estuvieron a la altura y tomaremos decisiones."}),
        ("Con el curso cerrado, ¿volvería a hacer el mismo mercado?",
         {'diplomatico': "Siempre hay retoques, pero la línea del club fue correcta.", 'humilde': "Cambiaría un par de cosas, con el diario del lunes es fácil.",
          'motivador': "Confío en esta base para ir por mucho más la próxima campaña.", 'ironico': "Si me dan una bola de cristal, prometo acertar el cien por ciento."}),
    ],

    # ── Memoria de la prensa: 5 jornadas después te recuerdan lo que dijiste ──
    'recuerdo_apuesta_ok': [
        ("Hace cinco fechas apostó fuerte por {n} y el tiempo le dio la razón. ¿Satisfecho?",
         {'elogioso': "Lo sabía. Tiene madera de crack y apenas empieza.", 'humilde': "El mérito es todo suyo por trabajar callado cada día.",
          'provocador': "La próxima vez que pronostique algo, tomen nota.", 'diplomatico': "Me alegra por él y por el club, pero seguimos enfocados."}),
        ("Usted apostó por {n} y está respondiendo en la cancha.",
         {'motivador': "Cuando confías en un jugador de verdad, te lo devuelve en cancha.", 'elogioso': "Es un lujo entrenarlo. Ojalá siga en esta racha.",
          'ironico': "A veces uno pega alguna predicción, déjeme disfrutarla.", 'evasivo': "Que no pare ahora. Lo que cuenta es el próximo partido."}),
        ("Con {n} cumpliendo su pronóstico, ¿le pide todavía más?",
         {'motivador': "No tiene techo. Va a seguir creciendo con este equipo.", 'agresivo': "Siempre se puede dar más. Aquí nadie se duerme.",
          'humilde': "Con que mantenga esta humildad y entrega me alcanza.", 'diplomatico': "Paso a paso, cuidando que llegue fino a lo importante."}),
    ],
    'recuerdo_apuesta_mal': [
        ("Hace cinco jornadas apostó fuerte por {n}, y todavía no convence.",
         {'motivador': "Mantengo mi palabra. Sigo creyendo a muerte en él.", 'humilde': "Me pasé de optimista. Le cargué presión de más y lo asumo.",
          'agresivo': "No cumplió hasta ahora y sabe que tiene que espabilar.", 'evasivo': "Las cuentas se hacen al final del año, no cada cinco fechas."}),
        ("Le pasamos factura: apostó fuerte por {n} y todavía no arranca.",
         {'humilde': "Tienen razón en recordármelo. Nos toca trabajar más con él.", 'provocador': "Guarden la grabación para el cierre de temporada, ya veremos.",
          'diplomatico': "El fútbol tiene rachas. Seguimos confiando en su calidad.", 'ironico': "Menos mal que no aposté la casa, entonces."}),
        ("¿Se arrepiente de haber puesto la vara tan alta para {n}?",
         {'motivador': "Nunca me arrepiento de creer en mis jugadores.", 'humilde': "Sí, debí darle más calma en lugar de ponerle titulares encima.",
          'agresivo': "La vara en {club} es alta para todos, diga yo lo que diga.", 'evasivo': "Ya está dicho. Ahora hay que jugar."}),
    ],
    'recuerdo_tiempo_ok': [
        ("Pidió paciencia con {n} hace cinco fechas y hoy ya despega. ¿Valió esperar?",
         {'elogioso': "Totalmente. Supo madurar y ahora es una pieza clave.", 'humilde': "Gracias a la gente por esperar. El trabajo siempre paga.",
          'provocador': "Los apurados querían sacarlo en dos semanas y ahí lo tienen.", 'diplomatico': "A veces el fútbol solo pide calma y confianza."}),
        ("Dijo que {n} necesitaba tiempo y hoy responde en cancha. ¿Qué cambió?",
         {'motivador': "Agarró confianza y el grupo lo arropó de maravilla.", 'diplomatico': "Se adaptó a los compañeros y entendió lo que pedimos.",
          'elogioso': "La calidad siempre estuvo ahí; solo faltaba ritmo.", 'ironico': "Que por fin le compraron un GPS para encontrar el área."}),
        ("Después de pedir calma con {n}, ¿ya vemos su versión definitiva?",
         {'motivador': "Todavía puede dar más. Esto es apenas el despegue.", 'humilde': "Va por buen camino, pero no hay que aflojar ahora.",
          'agresivo': "Ahora que arrancó, no le voy a dejar bajar el nivel.", 'evasivo': "Lo importante es que suma para {club}."}),
    ],
    'recuerdo_tiempo_mal': [
        ("Hace cinco fechas pidió tiempo para {n}, pero sigue sin despegar. ¿Hasta cuándo?",
         {'motivador': "Hasta que haga falta. Yo no suelto la mano de los míos.", 'humilde': "Esperaba ver más avance ya, no le voy a mentir.",
          'agresivo': "El tiempo se acaba para todos. Tiene que reaccionar ya.", 'evasivo': "Son procesos distintos para cada jugador."}),
        ("Ya pasaron cinco jornadas desde que pidió calma por {n} y nada cambia.",
         {'humilde': "Me equivoqué en los plazos. Tendremos que ajustar su rol.", 'diplomatico': "Seguimos trabajando con él en silencio para recuperarlo.",
          'provocador': "Si creen que cinco fechas definen a un futbolista, poco saben.", 'agresivo': "El que no aprovecha la paciencia pierde su sitio."}),
        ("¿Mantiene la paciencia con {n} o ya busca otra alternativa?",
         {'motivador': "Sigo confiando en que va a dar el salto con nosotros.", 'diplomatico': "Evaluamos todas las opciones del plantel cada semana.",
          'agresivo': "Aquí juega el que rinde. Nadie tiene cheque en blanco.", 'humilde': "Ojalá despierte pronto, pero el equipo está primero."}),
    ],
}

# Repreguntas cortas del mismo periodista (1 de cada 3 al responder provocador, evasivo o agresivo en mercado)
REPREGUNTAS = {
    'provocador': [
        ("¿No teme que esas palabras le pesen en el vestuario?",
         {'motivador': "Al contrario: a mi grupo le gusta que hable de frente.", 'humilde': "Si me pasé un poco, lo arreglo puertas adentro.",
          'provocador': "El vestuario sabe que digo la verdad sin filtros.", 'diplomatico': "Hablo con pasión, pero el respeto al plantel es total."}),
        ("¿Eso va con nombre y apellido o es para todo el mundo?",
         {'diplomatico': "No va contra nadie; solo defiendo a {club}.", 'provocador': "Al que le quede el saco, que se lo ponga.",
          'ironico': "Si le pongo nombre y apellido, usted se queda sin trabajo.", 'humilde': "Quizá sonó duro, pero no señalo a nadie."}),
        ("¿Seguro que no se va a arrepentir de decir eso hoy?",
         {'motivador': "Nunca. Confío a ciegas en lo que estamos armando.", 'humilde': "En el fútbol todo cambia, pero hoy lo siento así.",
          'provocador': "Anótelo con fecha y volvemos a hablar en un mes.", 'diplomatico': "Digo lo que creo con responsabilidad."}),
        ("¿Está buscando calentar el ambiente fuera de la cancha?",
         {'diplomatico': "Para nada, solo contesto lo que me preguntan.", 'provocador': "Si la verdad incomoda, no es culpa mía.",
          'ironico': "El ambiente ya venía calentito antes de que yo entrara.", 'motivador': "Solo quiero que la gente vea hambre en este club."}),
    ],
    'evasivo': [
        ("¿Eso es un sí o un no?",
         {'diplomatico': "Es un no hay nada que anunciar hoy.", 'humilde': "Entienda que no puedo decir más por respeto al club.",
          'agresivo': "Es que ya le contesté y no voy a repetirlo.", 'ironico': "Es un tal vez con corbata, apunte eso."}),
        ("¿Me está confirmando entonces que pasa algo ahí?",
         {'diplomatico': "No confirmo ni desmiento nada. Trabajamos en silencio.", 'humilde': "Solo prefiero ser prudente para no vender humo.",
          'provocador': "Usted escribe lo que quiere igual, diga yo lo que diga.", 'motivador': "Lo único confirmado es que este equipo va a competir."}),
        ("¿Por qué evita responder algo tan directo?",
         {'diplomatico': "Porque cuidar los tiempos protege al jugador y al club.", 'humilde': "Porque no quiero prometer cosas que no dependen solo de mí.",
          'agresivo': "Porque yo decido de qué hablo en esta sala.", 'ironico': "Para dejarle algo de misterio para la portada de mañana."}),
        ("¿Así cierra el tema delante de la afición?",
         {'motivador': "La afición quiere ver respuestas en la cancha, y ahí las daremos.", 'humilde': "La gente merece hechos, no promesas al aire.",
          'diplomatico': "Cuando haya algo concreto seremos los primeros en contarlo.", 'provocador': "Lo cierro porque el partido importa más que el chisme."}),
    ],
    'agresivo': [
        ("¿Es un recado directo para alguien del club?",
         {'diplomatico': "No. Todos remamos para el mismo lado en {club}.", 'agresivo': "Quien tiene que entender el mensaje ya lo entendió.",
          'humilde': "Hablo en caliente, pero todos queremos lo mejor aquí.", 'motivador': "Es pura exigencia para sacar lo mejor de cada uno."}),
        ("¿No cree que se está pasando de frenada con ese tono?",
         {'humilde': "Puede ser. A veces la exigencia me gana, pido disculpas.", 'agresivo': "Aquí se viene a ganar, no a repartir caramelos.",
          'diplomatico': "Lo digo con firmeza porque nos jugamos mucho.", 'ironico': "Cuando quiera suavidad, le traigo un té de manzanilla."}),
        ("¿Y si el plantel toma a mal esa dureza?",
         {'motivador': "Mis jugadores me conocen y saben que voy de frente por ellos.", 'humilde': "Hablaré con ellos mañana para que quede todo claro.",
          'agresivo': "El que no aguante la exigencia no puede estar en {club}.", 'diplomatico': "En el vestuario las cosas están muy claras y hay unión."}),
        ("¿Va a mantener ese discurso si las cosas se tuercen?",
         {'motivador': "Claro que sí. En las buenas y en las malas damos la cara.", 'humilde': "Si me equivoco seré el primero en reconocerlo.",
          'provocador': "No se van a torcer, así que ahorre la pregunta.", 'diplomatico': "Siempre respondo con trabajo, pase lo que pase."}),
    ],
}

# asunto -> tono -> qué mueve: n (moral del nombrado), otro (moral del compañero), plantel, aficion, directiva
_LLEGA = {'elogioso': {'otro': -2}, 'motivador': {'n': 2}, 'humilde': {'n': 1}, 'diplomatico': {'otro': 2},
          'provocador': {'n': 1, 'otro': -4}, 'agresivo': {'otro': -3}, 'ironico': {'n': -1, 'otro': -1},
          'evasivo': {'aficion': -.2}}
_LLEGA_SOLO = {**_LLEGA, 'elogioso': {'aficion': .2}, 'diplomatico': {'n': 1}, 'agresivo': {'n': -2}, 'provocador': {'n': 1, 'aficion': .2},
               'ironico': {'aficion': .2}}
_SALE = {'humilde': {'aficion': .4}, 'provocador': {'aficion': -.5}, 'agresivo': {'aficion': -.4, 'directiva': -1},
         'motivador': {'plantel': 1}, 'elogioso': {'aficion': .3}, 'diplomatico': {'directiva': 1},
         'ironico': {'aficion': -.2}, 'evasivo': {'aficion': -.2}}
_SEGUIMIENTO_N = {
    'elogioso': {'aficion': .2}, 'motivador': {'n': 2, 'plantel': 1}, 'humilde': {'n': 1, 'aficion': .2},
    'diplomatico': {'directiva': 1, 'n': 1}, 'provocador': {'n': 1, 'aficion': -.3}, 'agresivo': {'n': -3, 'aficion': -.2},
    'ironico': {'n': -1, 'aficion': .2}, 'evasivo': {'aficion': -.2},
}
_BALANCE = {
    'motivador': {'plantel': 2, 'aficion': .3}, 'humilde': {'aficion': .3}, 'diplomatico': {'directiva': 2},
    'provocador': {'aficion': .3, 'directiva': -1}, 'agresivo': {'plantel': -2, 'directiva': -1},
    'ironico': {'aficion': .2}, 'evasivo': {'aficion': -.3},
}
EFECTOS = {
    'negocia': {'elogioso': {'otro': -3, 'aficion': .3}, 'motivador': {'aficion': .3}, 'humilde': {'otro': 3},
                'diplomatico': {'directiva': 1}, 'provocador': {'aficion': -.3}, 'agresivo': {'aficion': -.4},
                'ironico': {'aficion': .2}, 'evasivo': {'aficion': -.2}},
    'renueva': {'elogioso': {'aficion': .2}, 'motivador': {'n': 3}, 'humilde': {'n': 3}, 'diplomatico': {'n': 1, 'directiva': 1},
                'provocador': {'n': -5}, 'agresivo': {'n': -4}, 'evasivo': {'n': -1}},
    'rechazo': {'elogioso': {'aficion': .3}, 'motivador': {'n': 2}, 'humilde': {'n': 3}, 'diplomatico': {'directiva': 1},
                'agresivo': {'n': -4}, 'provocador': {'aficion': .4}, 'evasivo': {'aficion': -.2}},
    'muchos': {'motivador': {'plantel': 1}, 'humilde': {'aficion': .2}, 'diplomatico': {'directiva': 1},
               'provocador': {'aficion': .3}, 'agresivo': {'plantel': -1}, 'ironico': {'aficion': .2}},
    'sin_fichar': {'motivador': {'plantel': 2}, 'humilde': {'aficion': .3}, 'agresivo': {'directiva': -3, 'aficion': .4},
                   'diplomatico': {'directiva': 1}, 'provocador': {'plantel': 1, 'aficion': -.3}, 'evasivo': {'aficion': -.3}},
    'sin_moverse': {'motivador': {'plantel': 2}, 'humilde': {'plantel': -1, 'aficion': .2}, 'diplomatico': {'directiva': 1},
                    'agresivo': {'directiva': -3, 'aficion': .3}, 'ironico': {'aficion': -.2}, 'evasivo': {'aficion': -.2}},
    **{k: _LLEGA for k in ('salto', 'repetido')},
    **{k: _LLEGA_SOLO for k in ('reemplazo', 'joven', 'veterano', 'caro', 'llega')},
    **{k: _SALE for k in ('se_va_figura', 'sin_relevo', 'al_rival', 'se_va', 'gratis')},
    # Seguimiento post-pase
    **{k: _SEGUIMIENTO_N for k in ('pase_debut', 'pase_primer_gol', 'pase_doblete', 'pase_sequia',
                                   'pase_revalorizado', 'pase_devaluado', 'pase_suplente', 'pase_lesion',
                                   'pase_contra_ex', 'pase_gol_ex', 'pase_reemplazo_rinde', 'pase_reemplazo_falla',
                                   'recuerdo_apuesta_ok', 'recuerdo_apuesta_mal', 'recuerdo_tiempo_ok', 'recuerdo_tiempo_mal')},
    'pase_vendido_brilla': _SALE,
    'pase_vendido_fracasa': {**_SALE, 'ironico': {'aficion': .2}, 'provocador': {'aficion': .2}},
    'pase_balance_mitad': _BALANCE,
    'pase_balance_cierre': _BALANCE,
    'repregunta_mercado': {
        'motivador': {'plantel': 1, 'aficion': .2}, 'humilde': {'aficion': .3}, 'diplomatico': {'directiva': 1},
        'provocador': {'aficion': -.4}, 'agresivo': {'plantel': -1, 'directiva': -1}, 'ironico': {'aficion': .2},
    },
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
    mercado = ((estado.get('datos_carrera') or {}).get('prensa') or {}).get('mercado') or {}
    guinos = mercado.get('guinos') or {}
    for nombre, guino in list(guinos.items()):
        if isinstance(guino, (list, tuple)) and len(guino) == 2 and isinstance(guino[1], int) and guino[1] < temp:
            del guinos[nombre]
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
        datos = dict(n=_corto(h['jugador']), de='' if str(h['de']).startswith('Libre') else h['de'], puesto=h['puesto'], edad=j.edad, monto=dinero(h['monto']) if h['monto'] > 0 else '')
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

    # 2b. recuerdos de lo que dijiste sobre un refuerzo hace 5+ jornadas
    try:
        from alpha_football import seguimiento_pases as SP
        pr_dc = ((estado.get('datos_carrera') or {}).get('prensa') or {}).get('mercado') or {}
        promesas = pr_dc.get('promesas') if isinstance(pr_dc, dict) else None
        if isinstance(promesas, dict):
            j_abs = SP._jornada_abs(estado)
            for nom_j, reg in list(promesas.items()):
                if not isinstance(reg, dict) or reg.get('cobrada'):
                    continue
                if int(reg.get('temporada', 0) or 0) != int(estado.get('temporada', 1) or 1):
                    continue                    # los goles vuelven a cero cada temporada: ya no se puede comparar
                if j_abs - int(reg.get('jornada_abs', j_abs) or 0) < JORNADAS_RECUERDO:
                    continue
                j = plantel.get(nom_j)
                if j is None or not j.disponible:
                    continue
                dg = max(0, int(getattr(j, 'goles', 0) or 0) - int(reg.get('g0', 0) or 0))
                dpj = max(0, int(getattr(j, 'partidos_jugados', 0) or 0) - int(reg.get('pj0', 0) or 0))
                nota = SP._promedio_nota(j)
                if reg.get('tipo') == 'apuesta':
                    bien = (getattr(j, 'posicion', '') == 'DEL' and dg >= 3) or (getattr(j, 'posicion', '') != 'DEL' and dg >= 2) or (dpj >= 3 and nota >= 7.2)
                    tema_r = 'recuerdo_apuesta_ok' if bien else 'recuerdo_apuesta_mal'
                else:
                    bien = (dpj >= 3 and nota >= 7.0) or dg >= 2
                    tema_r = 'recuerdo_tiempo_ok' if bien else 'recuerdo_tiempo_mal'
                pon(tema_r, f"recuerdo|{reg.get('tipo', 'tiempo')}|{nom_j}|{reg.get('jornada_abs', 0)}",
                    j, n=_corto(nom_j), cuantos=dg)
    except Exception as e_rec:
        logger.error(f"prensa: no se pudieron evaluar recuerdos de refuerzos: {e_rec}")

    # 2c. seguimiento de lo que pasó después de tus pases (debut, goles, sequía, valor, ex, balance...)
    try:
        from alpha_football import seguimiento_pases as SP
        for h_seg in SP.hechos_prensa(estado):
            tema_seg = h_seg.get('tipo', '')
            if tema_seg not in BANCO:
                continue
            n_id = h_seg.get('n_id')
            otro_id = h_seg.get('otro_id')
            quien_obj = next((j for j in mi.jugadores if j.id == n_id), None) if n_id is not None else None
            datos_seg = dict(h_seg.get('datos') or {})
            if datos_seg.get('monto') in ('libre', 'sin gastar'):
                datos_seg.pop('monto')
            if not tema_seg.startswith(('pase_vendido_', 'pase_balance_')):
                if (quien_obj is None or _corto(quien_obj.nombre_completo) != datos_seg.get('n') or
                        (h_seg.get('nombre_completo') and quien_obj.nombre_completo != h_seg['nombre_completo'])):
                    continue
                if tema_seg == 'pase_contra_ex':
                    liga_obj = estado.get('liga')
                    _, rival_prox = SP._proximo_partido(liga_obj, mi, {e.id: e for e in liga_obj.equipos})
                    if not quien_obj.disponible or getattr(rival_prox, 'nombre', None) != datos_seg.get('de'):
                        continue
                if tema_seg == 'pase_lesion':
                    if quien_obj.lesion_dias <= 0:
                        continue
                    datos_seg['cuantos'] = str(quien_obj.lesion_dias)
                elif not quien_obj.disponible:
                    continue
            otro_obj = next((j for j in mi.jugadores if j.id == otro_id), None) if otro_id is not None else None
            pon(tema_seg, f"seg|{h_seg['clave']}", quien_obj, otro_obj, **datos_seg)
    except Exception as e_seg:
        logger.error(f"prensa: no se pudieron leer hechos de seguimiento de pases: {e_seg}")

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
    if not isinstance(m.get('promesas'), dict):
        m['promesas'] = {}                  # {nombre_completo: {tipo, frase, jornada_abs, g0, pj0, cobrada}}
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
            for texto, respuestas, *promesas in BANCO[a['tema']]:
                try:
                    sirven.append((texto.format(**marcas), {k: v.format(**marcas) for k, v in respuestas.items()}, promesas[0] if promesas else {}))
                except KeyError:            # le falta un dato (por ejemplo, llegó libre y no hay club de origen)
                    continue
            if not sirven:
                continue
            texto, respuestas, promesas = azar.choice(sirven)
            hechas[a['clave']] = rueda
            for vieja in list(hechas)[:-RECUERDA]:
                del hechas[vieja]
            propio = (a['n_id'] is not None) and (a['tema'] in _TEMAS_CON_JUGADOR or a['clave'].split('|')[1] == 'llega')
            return {'texto': texto, 'respuestas': respuestas, 'usa_jugador': False,
                    'de': {'jugador': a['datos'].get('n', ''), 'jugador_id': a['n_id']} if propio else {},
                    'mercado': {'tema': a['tema'], 'n_id': a['n_id'], 'otro_id': a['otro_id'], 'n': a['datos'].get('n', ''),
                                'quien': _entero(estado, a), 'clave': a['clave'], 'promesas': promesas}}
    except Exception as e:
        logger.error(f"prensa: no se pudo armar la pregunta de mercado: {e}", exc_info=True)
    return None


def _entero(estado: dict, a: dict) -> str:
    if a['tema'] == 'negocia':
        return a['clave'].split('|')[2]
    if a['tema'].startswith('recuerdo_'):
        partes = a['clave'].split('|')
        return partes[3] if len(partes) > 3 else ''
    return ''


def repreguntar(estado: dict, conf: dict, tono: str) -> bool:
    """A veces (1 de cada 3) una respuesta provocadora, evasiva o agresiva de mercado genera una repregunta corta
    del mismo periodista, solo si cabe en el total de preguntas de la rueda y sin repetir texto."""
    try:
        if tono not in REPREGUNTAS or conf.get('habla') == 'jugador':
            return False
        m = (conf.get('pregunta') or {}).get('mercado')
        if not isinstance(m, dict) or m.get('repregunta'):
            return False
        preguntas = conf.get('preguntas')
        if not isinstance(preguntas, list) or not preguntas:
            return False
        total = 3 if conf.get('grande') else 2
        i_actual = int(conf.get('i', 0) or 0)
        i_sig = i_actual + 1
        cabe_reemplazo = i_sig < len(preguntas) and not preguntas[i_sig].get('recuerda')
        cabe_agregar = i_sig == len(preguntas) and len(preguntas) < total
        if not cabe_reemplazo and not cabe_agregar:
            return False
        rng = random.Random(f"{conf.get('clave')}:{conf.get('fase')}:{i_actual}:{tono}:repreg_m")
        if rng.randrange(3) != 0:
            return False
        vistas = {q.get('texto', '') for q in preguntas}
        marcas = {'club': conf.get('club') or getattr(estado.get('mi_equipo'), 'nombre', 'tu club'),
                  'n': m.get('n', '')}
        opciones = []
        for texto, respuestas in REPREGUNTAS[tono]:
            t_fmt = texto.format(**marcas)
            if t_fmt not in vistas:
                opciones.append((t_fmt, {k: v.format(**marcas) for k, v in respuestas.items()}))
        if not opciones:
            return False
        texto, respuestas = rng.choice(opciones)
        previa = preguntas[i_actual]
        nueva = {
            'texto': texto, 'respuestas': respuestas, 'usa_jugador': False,
            'jugador': '', 'jugador_id': '',
            'medio': previa.get('medio', 'serio'), 'periodista': previa.get('periodista', ''),
            'recuerda': '',
            'mercado': {'tema': 'repregunta_mercado', 'n_id': m.get('n_id'), 'otro_id': m.get('otro_id'),
                        'n': m.get('n', ''), 'quien': '', 'repregunta': True},
        }
        if cabe_reemplazo:
            preguntas[i_sig] = nueva
        else:
            preguntas.append(nueva)
        return True
    except Exception as error:
        logger.error(f"prensa: no se pudo armar repregunta de mercado: {error}", exc_info=True)
        return False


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

    # Memoria de respuestas sobre refuerzos (5 jornadas después te lo recuerdan)
    try:
        from alpha_football.prensa_efectos import _datos
        mem = _memoria(_datos(estado))
        if m['tema'].startswith('recuerdo_') and m.get('quien'):
            reg = mem['promesas'].get(m['quien'])
            if isinstance(reg, dict):
                reg['cobrada'] = True
        elif m['tema'] in _TEMAS_MEMORIA and m.get('n_id') is not None:
            frase = ((conf.get('pregunta') or {}).get('respuestas') or {}).get(tono, '')
            tipo_mem = (m.get('promesas') or {}).get(tono, '')
            if tipo_mem:
                j_nom = next((x for x in plantel if x.id == m.get('n_id')), None)
                if j_nom is not None:
                    from alpha_football import seguimiento_pases as SP
                    mem['promesas'][j_nom.nombre_completo] = {
                        'jugador': j_nom.nombre_completo,
                        'n': _corto(j_nom.nombre_completo),
                        'n_id': j_nom.id,
                        'tipo': tipo_mem,
                        'frase': frase,
                        'jornada_abs': SP._jornada_abs(estado),
                        'temporada': int(estado.get('temporada', 1) or 1),
                        'g0': int(getattr(j_nom, 'goles', 0) or 0),
                        'pj0': int(getattr(j_nom, 'partidos_jugados', 0) or 0),
                        'cobrada': False,
                    }
                    # Recortar memoria vieja para no inflar el guardado
                    for viejo in list(mem['promesas'])[:-30]:
                        del mem['promesas'][viejo]
                    aviso_m = ("La prensa anota tu pronóstico sobre " + _corto(j_nom.nombre_completo)
                               if tipo_mem == 'apuesta' else "La prensa anota que pediste paciencia con " + _corto(j_nom.nombre_completo))
                    textos.append(aviso_m)
    except Exception as e_mem:
        logger.error(f"prensa: no se pudo guardar memoria de mercado: {e_mem}")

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
    promesa = (m.get('promesas') or {}).get(tono)
    if promesa and m.get('n_id') is not None:
        avisos.insert(0, (True, "La prensa recordará tu pronóstico" if promesa == 'apuesta' else "La prensa recordará tu paciencia"))
    return [texto for pasa, texto in avisos if pasa][:2]
