# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — La rueda de prensa y las noticias señalan al que no rinde y celebran al imparable.

Lee hechos reales del plantel y del rival (`notas_recientes`, `promedio_nota`, `forma`, `goles`, `partidos_jugados`,
`overall`, `edad`, `moral`, `lesion_dias`, `estatus.fama/carino`, `capitan.de`, `alineacion_activa`, `historial_pases`).
Siempre exige dos o más notas seguidas (nunca una sola). Guarda memoria en `datos_carrera['prensa']['rendimiento']`
como JSON simple, incluida la promesa de sentar o mantener de titular a un jugador.
"""
from __future__ import annotations

import logging
import random
from typing import Optional

from alpha_football import capitan, estatus, forma, noticias as N, titulares as T
from alpha_football.posiciones import puesto_de

logger = logging.getLogger(__name__)

# Umbrales y frecuencias
PROB_RUEDA = 0.45               # ~45 % de las ruedas con algún caso traen pregunta de rendimiento
ENFRIAMIENTO_JUGADOR = 4        # ningún jugador se repite en 4 ruedas salvo por la memoria del banquillo
NOTA_MALA = 5.85                # umbral de mala nota (alineado con forma.UMBRAL_MALA)
NOTA_MUY_MALA = 5.5             # umbral de nota pésima (alineado con forma.UMBRAL_PESIMA)
NOTA_BUENA = 7.1                # buena nota sostenida
NOTA_IMPARABLE = 7.7            # nota altísima (alineado con forma.NOTA_IMPARABLE)
EDAD_JOVEN = 21
EDAD_VETERANO = 33
FAMA_ESTRELLA = 64              # umbral de «Estrella» en estatus.py
CARINO_SILBADO = 34             # cariño bajo: resistido o indiferente bajo
MIN_PARTIDOS_SECO = 5           # partidos sin gol para hablar de delantero seco
MIN_GOLES_RACHA = 4             # goles mínimos para hablar de goleador en racha
MONTO_CARO_MIN = 5_000_000      # monto mínimo para considerar caro un fichaje en cualquier club
ENFRIAMIENTO_NOTICIA = 6        # jornadas antes de poder repetir noticia del mismo jugador y tipo
RECUERDA_RUEDAS = 40
RECUERDA_JUGADORES = 80
MAX_PROMESAS_BANCO = 30

TEMAS_MAL = (
    'titular_flojo', 'estrella_apagada', 'goleador_seco', 'capitan_flojo', 'veterano_acabado',
    'joven_quemado', 'portero_dudoso', 'fichaje_caro_flojo', 'silbado', 'banco_mejor',
)
TEMAS_BIEN = (
    'imparable', 'goleador_en_racha', 'joven_explota', 'portero_muro', 'suplente_pide_sitio', 'renacido',
)
TEMAS_RIVAL = ('figura_rival_imparable', 'figura_rival_apagada')
TEMAS_MEMORIA = ('memoria_puso_titular', 'memoria_sento_titular')

# Prioridad base de cada caso (los recuerdos del banquillo siempre van primero)
PRIORIDAD = {
    'memoria_puso_titular': 120, 'memoria_sento_titular': 120,
    'fichaje_caro_flojo': 95, 'imparable': 94, 'capitan_flojo': 92, 'banco_mejor': 90,
    'silbado': 88, 'goleador_seco': 86, 'portero_dudoso': 85, 'renacido': 85,
    'estrella_apagada': 84, 'goleador_en_racha': 84, 'portero_muro': 82,
    'veterano_acabado': 80, 'joven_explota': 80, 'joven_quemado': 78,
    'suplente_pide_sitio': 76, 'figura_rival_imparable': 74, 'titular_flojo': 72,
    'figura_rival_apagada': 70,
}

# Las promesas incondicionales llevan su etiqueta junto a las respuestas.
# {n} jugador, {club} tu club, {rival} rival, {nota} nota reciente, {partidos}, {goles}, {edad}, {suplente}, {precio}
BANCO = {
    'titular_flojo': [
        ("¿Por qué insiste con {n} si viene promediando {nota} en sus últimos partidos?",
         {'elogioso': "Porque confío en su calidad. Sigue siendo titular en mi equipo.",
          'humilde': "Sé que está bajo y lo hablamos. En el próximo partido descansa un poco.",
          'agresivo': "Aquí nadie tiene coronita: si no despierta, va al banco sin discusión.",
          'evasivo': "El once lo armo mirando entrenamientos, no tablas de notas."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿Por qué no sienta en el banquillo a {n} después de tantas malas actuaciones?",
         {'motivador': "A los míos se los levanta jugando. No lo voy a sentar ahora.",
          'provocador': "Tranquilo: verá el próximo desde el banco hasta que vuelva a correr.",
          'diplomatico': "Valoramos todas las opciones pensando en lo mejor para {club}.",
          'ironico': "Si sentara a cada jugador por una mala racha, jugaría el utilero."}, {'motivador': 'sigue_titular', 'provocador': 'va_banco'}),
        ("¿{n} arrastra alguna molestia física o simplemente tiene la cabeza en otro lado?",
         {'diplomatico': "Está sano y comprometido. Solo le falta recuperar confianza.",
          'humilde': "Quizá le cargamos demasiados minutos y le vino bien bajar el ritmo.",
          'agresivo': "Molestia ninguna: le falta chispa y saldrá del once si no reacciona.",
          'evasivo': "Lo que pasa puertas adentro se arregla en el vestuario."}),
        ("En la tribuna dicen que a usted le tiembla el pulso para sacar a {n}. ¿Es cierto?",
         {'provocador': "A mí no me tiembla nada: le toca banco en el próximo partido.",
          'elogioso': "No es miedo, es convicción. {n} sigue siendo titular porque nos da mucho.",
          'ironico': "Lo único que me tiembla es el café cuando leo ciertas crónicas.",
          'diplomatico': "Respeto la opinión de la gente, pero decido con cabeza fría."}, {'elogioso': 'sigue_titular', 'provocador': 'va_banco'}),
        ("Con {n} en {nota}, ¿es problema del jugador o usted no le encuentra la vuelta?",
         {'humilde': "Asumo mi parte: debo ayudarle a sentirse más cómodo en la cancha.",
          'agresivo': "El plan está clarísimo. El que no rinde cede su sitio en el once.",
          'motivador': "Es una racha y la vamos a dar vuelta juntos. Confío a muerte en él.",
          'evasivo': "Cuando ganemos el próximo partido nadie se acordará de esa pregunta."}),
        ("La afición pierde la paciencia con {n}. ¿Hasta cuándo lo sostiene en el once?",
         {'elogioso': "Seguirá de titular. En cuanto le entre una buena jugada, todos aplaudirán.",
          'humilde': "Entiendo el murmullo y por eso empezará en el banco para despejarse.",
          'provocador': "El equipo lo hago yo, no una encuesta en la grada.",
          'diplomatico': "Trabajamos cada semana para que {n} vuelva a su mejor versión."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
    ],
    'estrella_apagada': [
        ("¿Qué piensa del bajo rendimiento de {n} ({nota}), que se supone que es una estrella?",
         {'elogioso': "Sigue siendo nuestra figura y no sale del once. Los cracks siempre vuelven.",
          'humilde': "Está lejos de su techo y somos los primeros en buscar cómo levantarlo.",
          'agresivo': "La fama no gana partidos. Jugando así, va al banco como cualquiera.",
          'diplomatico': "Incluso los grandes jugadores atraviesan baches. Confiamos en él."}, {'elogioso': 'sigue_titular', 'agresivo': 'va_banco'}),
        ("A {n} le pesa el cartel de figura en {club}. ¿No conviene darle un respiro?",
         {'motivador': "Al contrario: los cracks se destapan en cancha. Sigue siendo titular.",
          'humilde': "Puede ser. Por eso empezará en el banco para sacarse presión de encima.",
          'provocador': "Si le pesa la camiseta, que mire el partido sentado y reflexione.",
          'ironico': "Ojalá todos mis problemas fueran tener una estrella pasando un bache."}, {'motivador': 'sigue_titular', 'humilde': 'va_banco'}),
        ("La hinchada paga entrada para ver brillar a {n} y apenas marca {nota}. ¿Qué les dice?",
         {'humilde': "Que tienen razón en exigirle más y estamos trabajando para devolverle brillo.",
          'elogioso': "Que confíen: en cualquier tarde nos resuelve un partido él solo.",
          'agresivo': "Que yo también le exijo el doble: hoy le toca banco para reaccionar.",
          'evasivo': "El fútbol es colectivo, no un espectáculo de un solo nombre."}, {'agresivo': 'va_banco'}),
        ("¿No está desconectado {n} del resto del equipo o arrastra algo que no sabemos?",
         {'diplomatico': "Está metido con el grupo y sin lesiones; solo le falta afinar el toque.",
          'motivador': "Entrena como un león. En cuanto se suelte, volverá a ser imparable.",
          'agresivo': "Se desconectó solo en la cancha y así no puede seguir en el once.",
          'ironico': "Si tuviera la cabeza en otro lado, ya le habríamos pedido pasaporte."}),
        ("¿Se atreve a sentar a una figura como {n} o su nombre pesa más que su nivel?",
         {'provocador': "Aquí no manda el apellido: saldrá del once si sigue en este nivel.",
          'elogioso': "No lo voy a sentar por un par de partidos flojos. Es nuestro distinto.",
          'diplomatico': "Todas las decisiones se toman por rendimiento y pensando en {club}.",
          'humilde': "Es una decisión difícil, pero el escudo siempre está por encima de todos."}, {'elogioso': 'sigue_titular'}),
        ("¿Es culpa de {n} este apagón o usted no supo armar un equipo que lo potencie?",
         {'humilde': "Tomo nota: debo ajustar cómo le llega la pelota para que luzca más.",
          'agresivo': "El equipo genera de sobra. Es él quien debe despertarse y correr.",
          'motivador': "Nos vamos a levantar juntos. {n} va de arranque y responderá.",
          'evasivo': "El análisis táctico lo hago en la pizarra con mis jugadores."}, {'motivador': 'sigue_titular'}),
    ],
    'goleador_seco': [
        ("{n} lleva {partidos} partidos sin marcar un gol. ¿Por qué sigue insistiendo con él?",
         {'elogioso': "Porque abre espacios y pelea todas. Sigue siendo titular en mi once.",
          'humilde': "Nos preocupa la sequía; empezará en el banco para soltar la ansiedad.",
          'agresivo': "Un nueve vive del gol y sabe que así va al banco sin vueltas.",
          'diplomatico': "Los delanteros son de rachas y seguimos respaldando su trabajo."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco', 'agresivo': 'va_banco'}),
        ("Van {partidos} fechas sin goles de {n}. ¿No es hora de probar otro delantero?",
         {'motivador': "Cuando meta el primero caerán cinco seguidos. No lo voy a sentar.",
          'provocador': "Totalmente: en el próximo partido descansa y entra alguien con hambre.",
          'humilde': "Lo estamos evaluando en la semana porque el equipo necesita goles.",
          'evasivo': "La formación la verán una hora antes del pitazo inicial."}, {'motivador': 'sigue_titular', 'provocador': 'va_banco'}),
        ("Con {n} peleado con el arco, ¿le falta puntería al jugador o juego al equipo?",
         {'humilde': "Nos falta abastecerlo mejor. No le voy a echar toda la culpa a él.",
          'agresivo': "Las chances las tiene cada domingo y las falla. Debe despertar ya.",
          'motivador': "Apenas afine un poquito, vuelve a romper redes para {club}.",
          'ironico': "Estamos pensando en agrandar los arcos del entrenamiento a ver si entra."}),
        ("¿Cree que a {n} le pesa la ansiedad tras {partidos} partidos en blanco?",
         {'diplomatico': "Es humano querer cortar la racha rápido. Lo acompañamos con calma.",
          'motivador': "Tiene carácter de sobra. Seguirá de titular y nos dará alegrías.",
          'agresivo': "Si se bloquea frente al arco, verá el próximo desde el banco.",
          'humilde': "Un poco sí, y por eso le quitamos presión puertas adentro."}, {'motivador': 'sigue_titular'}),
        ("La grada suspira cada vez que {n} falla una ocasión. ¿Cómo lo protege?",
         {'elogioso': "Poniéndolo de titular y recordándole que confío en él al cien por ciento.",
          'humilde': "Dándole un respiro en el banco para que vuelva con la mente limpia.",
          'provocador': "El que no aguante un murmullo de la tribuna no puede ser nueve aquí.",
          'diplomatico': "Con trabajo diario y el apoyo de todos sus compañeros."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿Tiene miedo de sacar a {n} y romperle del todo la confianza?",
         {'motivador': "No es miedo: sé que los goleadores se curan jugando y metiendo una.",
          'provocador': "Más daño le hace seguir errando goles. Saldrá del once y punto.",
          'humilde': "Uno siempre mide eso, porque queremos recuperarlo, no hundirlo.",
          'evasivo': "No trabajo desde el miedo; decido lo mejor para ganar."}, {'provocador': 'va_banco'}),
    ],
    'capitan_flojo': [
        ("{n} lleva la cinta pero promedia {nota}. ¿Le está pesando ser capitán?",
         {'elogioso': "Jamás. Sigue siendo titular y nuestro referente dentro y fuera.",
          'humilde': "Carga mucha responsabilidad y quizá necesita descansar un partido.",
          'agresivo': "La cinta exige dar el ejemplo en cancha; si no rinde, va al banco.",
          'diplomatico': "Su liderazgo sigue intacto aunque atraviese unas fechas flojas."}, {'elogioso': 'sigue_titular'}),
        ("¿Por qué no sienta al capitán {n} si lleva varios partidos jugando mal?",
         {'motivador': "Porque un capitán se levanta dando la cara. No sale del once.",
          'provocador': "Porque estaba esperando que reaccionara, pero ya le toca banco.",
          'diplomatico': "Valoramos tanto su nivel actual como lo que ordena al grupo.",
          'evasivo': "Las decisiones sobre mi capitán no las debato en público."}, {'motivador': 'sigue_titular', 'provocador': 'va_banco'}),
        ("¿No pierde autoridad {n} en el vestuario cuando falla partido tras partido?",
         {'elogioso': "Al revés: el grupo lo respeta más porque nunca se esconde.",
          'diplomatico': "El vestuario está unido y sabe lo que {n} dio por {club}.",
          'agresivo': "La autoridad se gana jugando bien, no gritando. Debe mejorar ya.",
          'ironico': "El vestuario no vota al capitán por las notas del diario del lunes."}),
        ("¿Le da respeto tocar al capitán {n} aunque su rendimiento pida banquillo?",
         {'provocador': "A mí no me frena ninguna cinta: saldrá del once si sigue así.",
          'motivador': "Le tengo confianza, no miedo. Seguirá de titular y responderá.",
          'humilde': "Claro que pesa sacarlo, pero hablé con él y empezará en el banco.",
          'evasivo': "Todos los jugadores son iguales cuando armo la lista."}, {'motivador': 'sigue_titular', 'humilde': 'va_banco'}),
        ("Con el capitán en {nota}, ¿está distraído {n} o acusa el desgaste del grupo?",
         {'humilde': "El desgaste pega fuerte y quizás le pedimos demasiado sin rotarlo.",
          'diplomatico': "Está muy enfocado en {club}. Es solo una mala racha pasajera.",
          'agresivo': "Sin excusas de cansancio: el capitán debe empujar más que nadie.",
          'motivador': "Está entero y con rabia buena para dar un partidazo pronto."}),
        ("La afición le pide al capitán {n} que dé un paso al costado un par de fechas.",
         {'elogioso': "La gente pronto lo volverá a aplaudir. Es mi titular indiscutible.",
          'humilde': "Escuchamos con respeto y le daremos un respiro en el banco.",
          'provocador': "El capitán se queda si rinde; si no, verá el próximo desde el banco.",
          'diplomatico': "Agradecemos el apoyo de la hinchada y trabajamos para mejorar."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
    ],
    'veterano_acabado': [
        ("{n} ya tiene {edad} años y viene marcando {nota}. ¿Le pasó factura la edad?",
         {'elogioso': "Su oficio vale oro y sigue siendo titular. No lo jubilen tan pronto.",
          'humilde': "Con {edad} años hay que dosificarlo; en el próximo partido descansa.",
          'agresivo': "No miro la edad sino la cancha, y hoy va al banco por rendimiento.",
          'ironico': "Cada vez que lo jubilan termina jugando mejor que medio torneo."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco', 'agresivo': 'va_banco'}),
        ("Muchos dicen que el ritmo de la liga ya superó a {n}. ¿Por qué sigue jugando?",
         {'motivador': "Porque piensa dos segundos antes que el resto. No lo voy a sentar.",
          'diplomatico': "Aporta lectura y calma, aunque regularemos sus minutos con cabeza.",
          'provocador': "Esta semana ya vieron que nadie es eterno: empezará en el banco.",
          'evasivo': "Los que dicen eso no lo ven entrenar cada mañana."}, {'motivador': 'sigue_titular', 'provocador': 'va_banco'}),
        ("Con {edad} años y estas notas, ¿no está sosteniendo a {n} solo por gratitud?",
         {'agresivo': "Aquí no se regala nada por recuerdos. El que baja el nivel sale.",
          'elogioso': "Juega por fútbol, no por nostalgia. Seguirá de titular en {club}.",
          'humilde': "Le tenemos enorme cariño, pero el equipo exige piernas frescas.",
          'diplomatico': "Respetamos su trayectoria y evaluamos su aporte partido a partido."}, {'elogioso': 'sigue_titular'}),
        ("¿Es un bajón físico de {n} a sus {edad} años o su planteo lo deja expuesto?",
         {'humilde': "Debo protegerlo mejor tácticamente para que no corra de más.",
          'agresivo': "Si no llega a los cierres, cede su sitio en el once a uno más fresco.",
          'motivador': "Físicamente está bien; solo necesita un buen partido para soltarse.",
          'ironico': "Corre menos metros porque corre los que importan, aunque hoy no luzca."}),
        ("La grada comenta que {n} ya dio lo mejor de sí. ¿Qué le responde a la gente?",
         {'motivador': "Que no lo den por acabado: todavía tiene mucho fútbol para {club}.",
          'humilde': "Entiendo las dudas y por eso le toca banco para recargar energías.",
          'provocador': "Que guarden las críticas, que después tocan los aplausos.",
          'diplomatico': "Todos queremos lo mejor para el equipo y manejamos sus cargas."}, {'humilde': 'va_banco'}),
        ("¿No conviene sentar a {n} y darle cancha a piernas más jóvenes?",
         {'humilde': "Tiene sentido y vamos a rotar. Empezará de suplente el próximo.",
          'elogioso': "En los partidos bravos quiero su jerarquía. Sigue en el once.",
          'provocador': "Si los jóvenes corren más y juegan mejor, él verá el juego sentado.",
          'evasivo': "Jugarán los once que mejor lleguen, tengan veinte o cuarenta."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
    ],
    'joven_quemado': [
        ("{n} tiene apenas {edad} años y promedia {nota}. ¿No lo está quemando?",
         {'humilde': "Quizá lo apuramos de más. En el próximo partido descansa un poco.",
          'motivador': "No se quema: está aprendiendo a golpes de primera y saldrá más fuerte.",
          'agresivo': "Si quiere jugar en {club}, tiene que bancar la exigencia o ir al banco.",
          'diplomatico': "Lo cuidamos mucho cada semana y regulamos su carga con calma."}, {'humilde': 'va_banco'}),
        ("¿Por qué insiste con un chico de {edad} años como {n} cuando claramente sufre?",
         {'elogioso': "Porque tiene un talento enorme y necesita respaldo. Sigue siendo titular.",
          'humilde': "Tienen un punto: lo voy a proteger y empezará en el banco.",
          'provocador': "En primera no hay guardería. El que se achica cede su sitio en el once.",
          'diplomatico': "Crecer duele a veces, pero el cuerpo técnico está encima de él."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
        ("Al sostener a {n} pese a sus malas notas, ¿no expone demasiado al juvenil?",
         {'humilde': "Lo último que quiero es dañarlo; por eso le daremos un respiro.",
          'motivador': "Sacarlo a la primera mala tarde sería peor. Confiamos en su cabeza.",
          'agresivo': "Nadie le regaló el debut y tampoco le voy a regalar excusas.",
          'evasivo': "Con los chicos trabajamos en silencio, lejos del ruido."}),
        ("¿A {n} le pesa el salto a primera o su sistema le pide demasiado para {edad} años?",
         {'humilde': "Le pedimos tareas muy bravas muy pronto y voy a simplificarle el rol.",
          'diplomatico': "Es parte normal del proceso de adaptación de cualquier chico.",
          'agresivo': "Aquí todos tienen que cumplir lo mismo sin importar el documento.",
          'motivador': "Tiene descaro de sobra y pronto va a despegar, ya lo verán."}),
        ("En la tribuna piden cuidar a {n} y llevarlo de a poco desde el banco. ¿Coincide?",
         {'humilde': "Sí, es lo más sensato ahora mismo. Empezará de suplente y volverá bien.",
          'elogioso': "Agradezco el cariño, pero él está listo y sigue en el once.",
          'ironico': "Hace un mes pedían que jugara siempre y hoy piden guardarlo en algodón.",
          'diplomatico': "Buscamos el equilibrio justo entre darle minutos y protegerlo."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿No teme que estas tardes malas ({nota}) le rompan la confianza a {n}?",
         {'motivador': "Al contrario: el vestuario lo arropa y sabe que yo creo a ciegas en él.",
          'humilde': "Claro que me preocupa, por eso va a bajar revoluciones desde el banco.",
          'agresivo': "El que no aguanta dos malas notas no está hecho para ser figura.",
          'diplomatico': "Hablamos todos los días con él para mantenerle los pies firmes."}, {'humilde': 'va_banco'}),
    ],
    'portero_dudoso': [
        ("{n} dejó dudas en los últimos partidos ({nota}). ¿Pierde puntos por sostenerlo?",
         {'elogioso': "En absoluto. Es un arquerazo y seguirá bajo los palos.",
          'humilde': "Nos costaron caro algunos errores y empezará en el banco el próximo.",
          'agresivo': "Un portero no puede regalar goles: va al banco hasta que recupere nivel.",
          'diplomatico': "El puesto de arquero es el más ingrato; analizamos todo con calma."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco', 'agresivo': 'va_banco'}),
        ("¿Por qué no cambia de portero tras varias actuaciones flojas de {n}?",
         {'motivador': "Un arquero necesita respaldo, no guillotina. No lo voy a sentar.",
          'provocador': "El cambio ya está decidido: le toca banco en el próximo partido.",
          'diplomatico': "Confiamos en todos nuestros porteros y decidiremos antes del juego.",
          'evasivo': "De cambios en el arco hablo primero con los arqueros."}, {'motivador': 'sigue_titular', 'provocador': 'va_banco'}),
        ("¿Está nervioso {n} bajo los tres palos o arrastra algún problema físico?",
         {'diplomatico': "Físicamente está perfecto; solo busca volver a transmitir seguridad.",
          'humilde': "Se le notó un poco tenso y nos toca devolverle tranquilidad.",
          'agresivo': "Nervioso no se puede atajar en {club}. Tiene que despertar ya.",
          'ironico': "Si tuviera algo físico estaría en enfermería, no entrenando tiros."}),
        ("Cuando el portero duda, tiembla toda la defensa. ¿Cómo ve a la zaga con {n}?",
         {'motivador': "La defensa confía ciegamente en él. Seguirá en el arco sin debate.",
          'humilde': "Nos faltó comunicación atrás y trabajamos toda la semana en eso.",
          'agresivo': "El primero que debe dar calma es él, y si no puede saldrá del once.",
          'diplomatico': "Defendemos y fallamos todos juntos; no señalamos a un solo jugador."}, {'motivador': 'sigue_titular'}),
        ("La hinchada contiene la respiración en cada centro a {n}. ¿Seguirá de titular?",
         {'elogioso': "Seguirá de titular. Nos salvó muchas veces y volverá a hacerlo.",
          'humilde': "Entiendo el susto de la gente y por eso verá el próximo desde el banco.",
          'provocador': "La hinchada que aliente y deje el arco en manos del cuerpo técnico.",
          'evasivo': "El domingo sabrán quién se pone los guantes."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿Es un bache solo de {n} o su defensa lo está dejando vendido cada partido?",
         {'humilde': "Concedemos demasiados tiros claros y eso también explica su nota.",
          'agresivo': "Un arquero de {club} tiene que sacar pelotas difíciles y no lo hace.",
          'motivador': "Vamos a cerrar el arco entre todos empezando por el próximo juego.",
          'diplomatico': "Siempre hay cosas por ajustar tanto en la zaga como en la portería."}),
    ],
    'fichaje_caro_flojo': [
        ("Pagaron {precio} por {n} y apenas marca {nota}. ¿Fue dinero tirado a la basura?",
         {'elogioso': "Para nada. Sigue siendo titular y terminará valiendo el doble.",
          'humilde': "Hoy está por debajo de lo esperado y debemos ayudarle a arrancar.",
          'agresivo': "Con lo que costó tiene que dar mucho más. Así va al banco.",
          'diplomatico': "Las inversiones se evalúan a largo plazo, no por un mal tramo."}, {'elogioso': 'sigue_titular', 'agresivo': 'va_banco'}),
        ("¿Sigue poniendo a {n} solo porque costó {precio} y cuesta sentarlo?",
         {'provocador': "A mí me da igual la factura: saldrá del once si no rinde.",
          'motivador': "Lo pongo porque tiene clase de sobra. No lo voy a sentar.",
          'humilde': "El precio nunca me manda el once; de hecho, empezará en el banco.",
          'ironico': "Si jugaran los recibos bancarios pondría al contador de delantero."}, {'motivador': 'sigue_titular', 'humilde': 'va_banco'}),
        ("Con {n} costando {precio} y jugando mal, ¿la directiva ya le pidió explicaciones?",
         {'diplomatico': "La directiva confía en el proyecto y sabe que esto lleva trabajo.",
          'humilde': "Hablamos con total transparencia porque todos queremos verlo rendir.",
          'agresivo': "Yo pido nivel en la cancha; si {n} no responde, cede su sitio en el once.",
          'evasivo': "Mis charlas con la directiva quedan en la oficina."}),
        ("¿Le pesa a {n} la etiqueta de {precio} o está distraído desde que llegó?",
         {'humilde': "Llegar con ese precio mete presión extra y le cuesta soltarse.",
          'motivador': "Está metidísimo. En cuanto haga un gran partido nadie mirará el costo.",
          'agresivo': "El que firma por {precio} tiene que responder desde el primer mes.",
          'diplomatico': "Se está adaptando al club y el vestuario lo apoya mucho."}),
        ("La tribuna ya le recuerda a {n} lo que costó ({precio}). ¿Cómo lo maneja?",
         {'elogioso': "Arropándolo en la cancha: seguirá de titular hasta que explote.",
          'humilde': "Sacándolo del foco un partido; le toca banco para bajar la presión.",
          'provocador': "Que la gente mire el juego y deje la calculadora en casa.",
          'diplomatico': "Es normal la exigencia en {club} y él sabrá revertirla."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿Falló {n} o falló usted en cómo usar al fichaje de {precio}?",
         {'humilde': "Asumo que todavía estoy afinando dónde rinde mejor en nuestro esquema.",
          'agresivo': "Lo pongo en su sitio natural; lo que falta es actitud y fútbol suyo.",
          'motivador': "No falló nadie: solo falta un poco de chispa y va a brillar.",
          'evasivo': "El balance del fichaje lo hacemos cuando acabe la temporada."}),
    ],
    'silbado': [
        ("La tribuna ya silba a {n} y su nota ({nota}) no ayuda. ¿Por qué sigue jugando?",
         {'elogioso': "Porque tiene personalidad para revertirlo. Sigue siendo titular.",
          'humilde': "Ese clima no le ayuda a nadie; empezará en el banco para calmar aguas.",
          'agresivo': "Los silbidos se callan jugando bien, y hoy va al banco por su nivel.",
          'diplomatico': "Entendemos el fastidio de la gente y trabajamos para reconciliarlos."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco', 'agresivo': 'va_banco'}),
        ("¿No empeora la relación de {n} con la grada si insiste en ponerlo de arranque?",
         {'humilde': "Sí, por eso en el próximo partido descansa y bajamos la tensión.",
          'motivador': "Al contrario: si lo escondo ahora, no vuelve más. Va de arranque.",
          'provocador': "Yo armo el equipo para ganar, no para ganar concursos de aplausos.",
          'evasivo': "El domingo la pelota dirá si acertamos o no."}, {'motivador': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿Los silbidos tienen afectado a {n} o simplemente no le está saliendo nada?",
         {'humilde': "Claro que le duelen; ningún futbolista disfruta que su casa lo silbe.",
          'motivador': "Es fuerte de cabeza y va a transformar esos silbidos en ovación.",
          'agresivo': "Si los silbidos lo achican, verá el próximo desde el banco.",
          'diplomatico': "Está enfocado en entrenar fuerte para ganarse otra vez a la gente."}),
        ("¿Qué le dice a la hinchada que pide a gritos que siente a {n}?",
         {'humilde': "Que los escucho y comprendo su enojo; vamos a cuidar al equipo.",
          'elogioso': "Que lo apoyen cuando más cuesta, porque {n} nos va a dar alegrías.",
          'provocador': "Que el lunes pueden criticar, pero durante el partido hay que alentar.",
          'diplomatico': "Respeto siempre a la tribuna y tomo decisiones pensando en {club}."}),
        ("¿No ve a {n} desconectado del club tras tantos roces con la afición?",
         {'diplomatico': "Nada de eso: entrena con respeto y quiere dar vuelta esta historia.",
          'agresivo': "Si no está metido al cien por ciento, saldrá del once sin dudas.",
          'motivador': "Quiere revancha con esta camiseta y lo va a demostrar pronto.",
          'ironico': "Cuando meta un buen partido volverán a pedirle fotos a la salida."}),
        ("¿Es justo que la grada la tome solo con {n} o usted también carga culpa?",
         {'humilde': "El primer responsable soy yo, que lo pongo y armo el equipo.",
          'agresivo': "Cada uno responde por lo suyo en el césped y él quedó en deuda.",
          'motivador': "Aquí ganamos y perdemos todos juntos. Vamos a sacar esto adelante.",
          'evasivo': "No me toca juzgar a la tribuna, sino preparar el próximo partido."}),
    ],
    'banco_mejor': [
        ("{suplente} viene rindiendo mucho mejor que {n} ({nota}). ¿Por qué no lo sienta?",
         {'elogioso': "Valoro a {suplente}, pero {n} sigue siendo titular por lo que aporta.",
          'humilde': "{suplente} se ganó su chance: {n} empezará en el banco el próximo.",
          'provocador': "Buena observación: a {n} le toca banco y le abrimos paso a {suplente}.",
          'diplomatico': "Tener esa competencia sana es lo mejor que le puede pasar a {club}."}, {'elogioso': 'sigue_titular', 'humilde': 'va_banco', 'provocador': 'va_banco'}),
        ("¿Qué más tiene que hacer {suplente} para quitarle el puesto a {n}?",
         {'humilde': "Nada más: ya hizo méritos y {n} verá el próximo desde el banco.",
          'motivador': "Seguir apretando así. Tendrá muchos minutos, pero {n} sigue en el once.",
          'agresivo': "El puesto no es de nadie: {n} saldrá del once si no iguala ese nivel.",
          'diplomatico': "Los dos son importantes y cada partido pide un perfil distinto."}, {'motivador': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿No hay favoritismos al dejar en el banco a {suplente} mientras {n} falla?",
         {'provocador': "Favoritismos ninguno. De hecho, {n} va al banco por rendimiento.",
          'diplomatico': "Jamás hubo favoritismos; miramos la semana entera, no solo un rato.",
          'elogioso': "Confío en {n} como titular y sé que {suplente} entiende su rol.",
          'ironico': "El único favorito mío es el que me hace ganar los tres puntos."}, {'elogioso': 'sigue_titular', 'provocador': 'va_banco'}),
        ("La afición corea a {suplente} y señala a {n}. ¿Veremos el cambio en el once?",
         {'humilde': "Sí, es momento de premiar el presente: {n} empezará de suplente.",
          'motivador': "A {n} no lo voy a sentar por presión externa, aunque {suplente} suma mucho.",
          'agresivo': "Aquí juega el que rinde, y hoy {suplente} pide cancha a gritos.",
          'evasivo': "La alineación la sabrán cuando salgan a calentar."}, {'motivador': 'sigue_titular', 'humilde': 'va_banco'}),
        ("¿Le da miedo sacar a {n} para darle la titularidad a {suplente}?",
         {'provocador': "Cero miedo: {n} cede su sitio en el once cuando otro está mejor.",
          'elogioso': "No es miedo, es creer en mi titular. {n} va de arranque.",
          'humilde': "No es fácil decidir, pero el nivel de {suplente} nos obliga a mover fichas.",
          'diplomatico': "Respeto mucho a ambos y elegiré pensando solo en el rival."}, {'elogioso': 'sigue_titular'}),
        ("Con {suplente} en gran nivel y {n} apagado, ¿qué mensaje manda si no cambia?",
         {'humilde': "Tienen razón: el vestuario necesita ver meritocracia y {n} va al banco.",
          'motivador': "Que en este equipo se confía en los procesos y todos tendrán su hora.",
          'agresivo': "El mensaje es claro: nadie se duerme o pierde el puesto al instante.",
          'evasivo': "Los mensajes al plantel los doy en el vestuario, no en micrófonos."}, {'humilde': 'va_banco'}),
    ],

    # ── CASOS BIEN (4+ preguntas por caso) ──
    'imparable': [
        ("{n} está imparable con notas de {nota}. ¿Es el mejor jugador del torneo hoy?",
         {'elogioso': "Sin duda. Está jugando a otro ritmo y es un lujo tenerlo en {club}.",
          'humilde': "Está en un momento bárbaro, pero el mérito es de todo el grupo.",
          'provocador': "Que los rivales busquen cómo frenarlo, porque hoy no hay manera.",
          'diplomatico': "Está muy fino y ojalá sostenga este nivel con los pies en la tierra."}),
        ("¿Qué está comiendo {n} para encadenar semejantes partidazos ({nota})?",
         {'ironico': "Agua, entrenamiento y muchas ganas de dejar rivales por el camino.",
          'elogioso': "Es puro talento y trabajo diario. Nadie le regaló este presente.",
          'motivador': "Contagia a todo el vestuario: cuando él vuela, el equipo vuela.",
          'agresivo': "Que no se relaje ahora: le voy a exigir exactamente lo mismo el domingo."}),
        ("Con {n} en este nivel, ¿no teme que {club} dependa demasiado de él?",
         {'diplomatico': "Un buen equipo siempre potencia a su figura, y aquí suman todos.",
          'motivador': "Tenemos un plantel fuerte que le da la plataforma para brillar.",
          'provocador': "Bendita dependencia tener un jugador que rompe cualquier partido.",
          'humilde': "Trabajamos para no depender de uno solo, aunque hoy disfrutemos su racha."}),
        ("¿Cómo hace para que a {n} no se le suban los humos tras esta racha imparable?",
         {'humilde': "Es un chico sencillo; sabe que en el fútbol todo cambia en una semana.",
          'agresivo': "Al primer entrenamiento flojo le bajo los humos en dos segundos.",
          'elogioso': "Con profesionales así da gusto: quiere ganar todavía más cosas.",
          'evasivo': "De su cabeza me ocupo yo. Ustedes disfruten su fútbol."}),
    ],
    'goleador_en_racha': [
        ("{n} ya suma {goles} goles en {partidos} partidos. ¿Está en modo intratable?",
         {'elogioso': "Cada pelota que toca en el área es medio gol. Está sensacional.",
          'humilde': "Atraviesa una racha enorme gracias también a sus compañeros.",
          'provocador': "Los arqueros rivales ya sueñan con él antes de pisar la cancha.",
          'agresivo': "Bien por los {goles} goles, pero quiero que meta el doble antes de junio."}),
        ("Con {goles} tantos a este ritmo, ¿pelea {n} por ser el goleador del torneo?",
         {'motivador': "Tiene hambre y calidad de sobra para llevarse ese premio.",
          'diplomatico': "Lo primero es que sus goles sirvan para que {club} sume puntos.",
          'ironico': "Si sigue así vamos a tener que comprarle una vitrina solo para balones.",
          'humilde': "Falta mucho torneo; que siga trabajando igual y los números vendrán."}),
        ("¿Esta racha de {n} es puro olfato suyo o mérito del juego ofensivo de {club}?",
         {'elogioso': "El equipo genera, pero definir así es cosa de goleadores tocados.",
          'motivador': "Es un trabajo colectivo redondo: todos juegan para que él celebre.",
          'diplomatico': "Las dos cosas van de la mano cuando un vestuario cree en una idea.",
          'provocador': "Cuando se juntan buen juego y un matador, pasa lo que están viendo."}),
        ("¿Se puede frenar a un delantero que lleva {goles} goles y promedia {nota}?",
         {'provocador': "Que prueben con dos marcas si quieren, igual encontrará el hueco.",
          'humilde': "En el fútbol siempre llegan partidos cerrados y hay que estar listos.",
          'elogioso': "Con su movilidad y pegada hoy es casi imposible pararlo.",
          'evasivo': "Que se preocupen los técnicos rivales; yo solo disfruto entrenarlo."}),
    ],
    'joven_explota': [
        ("Con {edad} años, {n} está explotando con {nota}. ¿Ya es intocable en el once?",
         {'elogioso': "Juega como un veterano con el descaro de los {edad}. Se ganó el sitio.",
          'humilde': "Está brillante, pero iremos con calma para que siga creciendo sano.",
          'motivador': "El futuro de {club} ya llegó y se llama {n}.",
          'agresivo': "Intocable no hay nadie: si baja los brazos, vuelve a pelear el puesto."}),
        ("¿Cómo le cuida la cabeza a un chico de {edad} años que hoy todos alaban?",
         {'diplomatico': "Con cercanía, trabajo diario y el ejemplo de los referentes del plantel.",
          'humilde': "Recordándole que apenas empezó y que le queda muchísimo por aprender.",
          'ironico': "Le escondemos los diarios y le damos el doble de rondos en práctica.",
          'motivador': "Tiene una madurez tremenda; disfruta el balón y quiere ganar aquí."}),
        ("¿No teme que vengan clubes grandes a llevarse a {n} tras esta explosión?",
         {'provocador': "Que traigan una montaña de dinero, porque aquí está feliz y no se toca.",
          'diplomatico': "Tiene contrato y sabe que {club} es el mejor sitio para crecer.",
          'humilde': "Es el precio de formar y potenciar talento; ojalá lo disfrutemos años.",
          'evasivo': "No pienso en rumores, solo en el partido que viene."}),
        ("¿Esperaba este nivel tan alto de {n} a sus {edad} años?",
         {'elogioso': "Lo veíamos entrenar y sabíamos que tenía algo especial.",
          'humilde': "Nos sorprendió a todos por la rapidez con la que se adueñó del campo.",
          'motivador': "Cuando confías en los jóvenes de verdad, te responden así.",
          'agresivo': "Todavía no mostró ni la mitad de lo que le voy a exigir."}),
    ],
    'portero_muro': [
        ("{n} es un muro bajo los palos ({nota}). ¿Cuántos puntos les lleva salvados?",
         {'elogioso': "Un montón. Está atajando pelotas que parecían gol cantado.",
          'humilde': "Nos da una vida extra cada fecha, y la defensa también ayuda mucho.",
          'provocador': "Para hacerle un gol hoy hay que pedir turno y sacar número.",
          'diplomatico': "Su regularidad nos da una base muy sólida para competir arriba."}),
        ("El arco de {club} parece cerrado con candado gracias a {n}. ¿Qué destaca de él?",
         {'elogioso': "Su calma y sus reflejos: transmite paz a todo el estadio.",
          'motivador': "Su hambre. Grita, ordena y contagia seguridad a los diez de adelante.",
          'humilde': "El trabajo silencioso de cada mañana con el preparador de arqueros.",
          'ironico': "Que a veces sospecho que tiene cuatro brazos debajo de los guantes."}),
        ("¿Es {n} ahora mismo el mejor portero de toda la liga?",
         {'provocador': "Miren sus atajadas y busquen uno mejor; no lo van a encontrar.",
          'diplomatico': "Hay grandes arqueros, pero yo no cambio a {n} por ninguno.",
          'humilde': "Que hablen los números al final del año; hoy estamos felices con él.",
          'agresivo': "Es buenísimo, pero no quiero que se duerma ni un solo minuto."}),
        ("Con {n} en este nivel, ¿se anima el equipo a atacar más sabiendo que él responde?",
         {'motivador': "Claro que sí: tener un seguro así atrás libera a todo el plantel.",
          'diplomatico': "Siempre buscamos equilibrio, pero su presente nos da enorme confianza.",
          'elogioso': "Nos permite arriesgar sabiendo que detrás hay un gigante.",
          'evasivo': "Nuestro plan no cambia, aunque con él dormimos más tranquilos."}),
    ],
    'suplente_pide_sitio': [
        ("{n} apenas jugó {partidos} partidos pero promedia {nota}. ¿Por qué no es titular?",
         {'diplomatico': "Porque hay gran competencia en su puesto, pero se está ganando minutos.",
          'humilde': "Me pone las cosas dificilísimas cada semana y pronto tendrá su premio.",
          'motivador': "Esa rebeldía positiva es lo que hace grande a un plantel.",
          'evasivo': "Solo entran once de arranque y los partidos también se ganan desde el banco."}),
        ("Cada vez que entra {n} cambia el ritmo del equipo. ¿Qué más debe demostrar?",
         {'elogioso': "Nada: está demostrando calidad y profesionalismo ejemplar.",
          'humilde': "A veces peco de repetir el once y él me recuerda que está listo.",
          'agresivo': "Que siga mordiendo así cada minuto; nadie tiene el puesto comprado.",
          'diplomatico': "Su momento de arranque está muy cerca si sostiene este nivel."}),
        ("La hinchada pide ver a {n} desde el primer minuto. ¿Lo piensa poner de titular?",
         {'motivador': "Me encanta que la gente reconozca su entrega. Va a jugar muchísimo.",
          'diplomatico': "Lo evaluamos cada semana según lo que nos pida el rival.",
          'provocador': "Qué lindo problema tener suplentes que la rompen así.",
          'ironico': "Si pudiera jugar con doce en cancha, {n} entraba fijo mañana."}),
        ("¿No teme que {n} se canse de esperar pese a rendir en {nota}?",
         {'humilde': "Hablo mucho con él para que sepa cuánto lo valoramos en {club}.",
          'motivador': "Sabe que es pieza clave y que su oportunidad grande llega pronto.",
          'agresivo': "El que trabaja así termina jugando; el que se queja, no.",
          'diplomatico': "Es un profesional de los pies a la cabeza y entiende los tiempos."}),
    ],
    'renacido': [
        ("{n} venía muy cuestionado y volvió con {nota}. ¿Qué cambió en él?",
         {'elogioso': "Nunca perdió la calidad; solo recuperó confianza y volvió a disfrutar.",
          'humilde': "El mérito es todo suyo por agachar la cabeza y trabajar el doble.",
          'provocador': "Los que lo daban por perdido ahora tienen que guardar sus notas.",
          'motivador': "Sintió el respaldo del vestuario y devolvió esa fe en la cancha."}),
        ("Tras superar su mal momento, ¿ya vemos otra vez al mejor {n}?",
         {'motivador': "Y todavía tiene margen para crecer más. Esto recién empieza.",
          'diplomatico': "Dio un paso enorme y ahora toca sostener esta regularidad.",
          'elogioso': "Volvió con hambre y fútbol; da gusto verlo sonreír con la pelota.",
          'agresivo': "Volvió a lo que debe ser siempre; no le voy a dejar relajarse."}),
        ("¿Este resurgir de {n} es mérito del jugador o de su paciencia como técnico?",
         {'humilde': "Todo del jugador. Yo solo intenté no soltarle la mano cuando costaba.",
          'diplomatico': "Es un triunfo compartido entre él, el vestuario y el cuerpo técnico.",
          'provocador': "Un poco de ambos: sostener a un jugador cuando todos dudan también cuenta.",
          'ironico': "Digamos que le cambiamos las pilas y funcionó de maravilla."}),
        ("¿Sirve la historia de {n} como ejemplo para el resto del plantel?",
         {'motivador': "Totalmente: demuestra que con trabajo y carácter todo se da vuelta.",
          'elogioso': "Es un espejo para todos. Nunca bajó los brazos y ahí tiene su premio.",
          'diplomatico': "Refuerza la idea de que en {club} confiamos en los procesos.",
          'evasivo': "Lo importante es que volvió en gran nivel y ayuda al equipo."}),
    ],

    # ── CASOS RIVAL (solo en la previa, 4 preguntas por caso) ──
    'figura_rival_imparable': [
        ("{n}, de {rival}, llega imparable ({nota}). ¿Prepara un plan especial para pararlo?",
         {'diplomatico': "Respetamos mucho su momento y ajustaremos ayudas sin perder nuestra idea.",
          'provocador': "Que venga en racha: el domingo se va a chocar con nuestra defensa.",
          'humilde': "Es un jugadorazo y nos obligará a jugar muy concentrados los noventa.",
          'agresivo': "No lo vamos a dejar respirar ni recibir cómodo una sola pelota."}),
        ("¿Le quita el sueño enfrentar a {n} justo en su mejor racha con {rival}?",
         {'motivador': "Al contrario: a mi plantel le encantan estos retos contra los mejores.",
          'humilde': "Preocupa, claro, pero confío en que nuestro bloque sabrá cerrarlo.",
          'ironico': "Dormí como un tronco; que no duerma él pensando en cómo pasarnos.",
          'diplomatico': "Analizamos sus movimientos con respeto, igual que al resto de {rival}."}),
        ("¿Marca personal sobre {n} o trabajo en bloque para frenar a la figura de {rival}?",
         {'diplomatico': "Siempre en bloque: al talento se lo frena acortando espacios juntos.",
          'agresivo': "Bien encimado desde el primer minuto para que sienta la marca.",
          'motivador': "Si nosotros tenemos la pelota, {n} correrá detrás nuestro.",
          'evasivo': "Si le cuento el plan ahora, se lo ahorro al técnico de {rival}."}),
        ("En {rival} dicen que nadie puede frenar a {n}. ¿Qué opina?",
         {'provocador': "Es fácil decir eso antes de visitar a {club}. Ya veremos en el campo.",
          'humilde': "Por algo viene en {nota}; tendremos que hacer un partido perfecto.",
          'motivador': "Confío a muerte en mis defensas y en el carácter de este grupo.",
          'ironico': "Todas las rachas se acaban algún día, ojalá sea este domingo."}),
    ],
    'figura_rival_apagada': [
        ("{n}, la figura de {rival}, llega muy apagado ({nota}). ¿Es una ventaja para {club}?",
         {'humilde': "Ni un poco: los cracks pueden despertar en cualquier jugada aislada.",
          'provocador': "Si anda dormido, nos encargaremos de que siga así toda la tarde.",
          'diplomatico': "Nosotros respetamos a {rival} entero, esté en racha o no {n}.",
          'motivador': "Nuestra ventaja es cómo jugamos nosotros, no el bache de nadie."}),
        ("¿Se fía del mal momento de {n} o teme que despierte justo contra ustedes?",
         {'humilde': "Siempre temo a un gran jugador herido en su orgullo. Máxima alerta.",
          'ironico': "Ojalá elija la semana que viene para acordarse de jugar bien.",
          'agresivo': "Si quiere despertar contra nosotros, se va a llevar un golpe de realidad.",
          'diplomatico': "Lo prepararemos como si viniera en su mejor momento del año."}),
        ("¿Van a buscar cargar el juego por la zona de {n} viendo su flojo presente?",
         {'diplomatico': "Buscaremos los espacios que deje {rival} como equipo, sin obsesionarnos.",
          'provocador': "Si muestra dudas, claro que vamos a apretar justo ahí.",
          'motivador': "Saldremos a imponer nuestro fútbol sin especular con nombres.",
          'evasivo': "El plan táctico queda guardado hasta que ruede el balón."}),
        ("En la previa todos hablan del bajón de {n} en {rival}. ¿Cómo lo analiza?",
         {'diplomatico': "No opino de momentos ajenos; bastante tengo con preparar a {club}.",
          'humilde': "El fútbol es de rachas y un futbolista así siempre merece cuidado.",
          'provocador': "Más que su bajón, a {rival} debería preocuparle cómo llegamos nosotros.",
          'ironico': "Cuando la prensa entierra a una figura rival, yo pongo doble candado."}),
    ],

    # ── MEMORIA DEL BANQUILLO (4 preguntas por caso) ──
    'memoria_puso_titular': [
        ("Dijo que {n} iba al banco y lo puso de titular igual. ¿Por qué cambió de idea?",
         {'humilde': "Cambié sobre la marcha pensando en el equipo y asumo la contradicción.",
          'provocador': "El entrenador soy yo y decido hasta el último minuto quién juega.",
          'diplomatico': "Lo vi muy bien en los últimos entrenamientos y mereció seguir.",
          'evasivo': "No voy a dar explicaciones por cada ajuste de último momento."}),
        ("Prometió banquillo para {n} y arrancó jugando. ¿Le faltó coraje para sentarlo?",
         {'humilde': "Puede sonar feo afuera, pero sentí que el partido pedía su experiencia.",
          'agresivo': "A mí nadie me marca la agenda: pongo al que creo mejor y punto.",
          'motivador': "Me convenció entrenando a tope y quise premiar esa reacción.",
          'diplomatico': "Entiendo la sorpresa, pero lo único que manda aquí es {club}."}),
        ("La hinchada recuerda que usted mandó a {n} al banco y luego fue titular. ¿Qué les dice?",
         {'humilde': "Que tienen razón en marcarlo y prometo hablar menos antes de decidir.",
          'motivador': "Que lo hice buscando lo mejor para el grupo y {n} respondió entrenando.",
          'provocador': "Que la palabra que importa es el resultado, no una frase en caliente.",
          'evasivo': "Lo dicho en otra rueda ya pasó; hoy miro el partido."}),
        ("¿No pierde credibilidad en el vestuario al decir que {n} salía y dejarlo igual?",
         {'humilde': "Hablé de frente con el grupo para explicar el cambio y ser justo.",
          'diplomatico': "El plantel conoce mis motivos y el vestuario sigue unido.",
          'agresivo': "Mi credibilidad la mide el trabajo diario, no las grabadoras de aquí.",
          'ironico': "Por suerte las alineaciones se entregan en la planilla y no en prensa."}),
    ],
    'memoria_sento_titular': [
        ("Aseguró que {n} seguía siendo titular y terminó en el banco. ¿Qué pasó?",
         {'humilde': "Me apresuré al prometerlo; al final el partido pedía otra cosa.",
          'diplomatico': "Fue una decisión táctica pensando en el rival, sin nada contra él.",
          'agresivo': "Aquí los puestos se ganan cada día y vi mejor a otro compañero.",
          'evasivo': "Son decisiones del cuerpo técnico que no ventilo en sala."}),
        ("Prometió que {n} no salía del once y lo sentó igual. ¿No golpea eso al jugador?",
         {'humilde': "Claro que duele y ya hablé con él pidiéndole disculpas por el ruido.",
          'motivador': "Sabe que cuento con él y que volverá con más ganas todavía.",
          'provocador': "Nadie se muere por empezar en el banco un partido en {club}.",
          'diplomatico': "Lo entendió como un profesional y seguirá peleando su lugar."}),
        ("La prensa y la grada tomaron nota: respaldó a {n} como titular y lo dejó afuera.",
         {'humilde': "Asumo el error de haber hablado de más antes de cerrar el equipo.",
          'diplomatico': "En el fútbol las semanas cambian y uno elige lo mejor para ganar.",
          'agresivo': "No voy a poner a alguien solo para quedar bien con los diarios.",
          'evasivo': "Me equivoque o acierte, la responsabilidad del once es mía."}),
        ("¿Cómo queda su palabra ante {n} después de garantizarle el puesto y sentarlo?",
         {'humilde': "Lo hablamos cara a cara con sinceridad; no volveré a asegurar puestos.",
          'diplomatico': "Mi relación con {n} es clara y respetuosa, más allá de un partido.",
          'provocador': "Mi palabra es con el escudo de {club}, no con ningún titular fijo.",
          'ironico': "Aprendí la lección: desde hoy no confirmo ni al aguatero."}),
    ],
}

# asunto -> tono -> qué mueve: n (moral del jugador), otro (moral del suplente/compañero), plantel, aficion, directiva
_MAL_BASE = {
    'elogioso': {'n': 3, 'aficion': -.4},
    'motivador': {'n': 2, 'aficion': -.2},
    'humilde': {'n': 1, 'aficion': .3},
    'diplomatico': {'n': 1, 'directiva': 1},
    'provocador': {'n': -2, 'aficion': .3},
    'agresivo': {'n': -3, 'aficion': .3, 'directiva': 1},
    'ironico': {'n': -2, 'aficion': .2},
    'evasivo': {'aficion': -.3},
}
_BIEN_BASE = {
    'elogioso': {'n': 3, 'aficion': .4},
    'motivador': {'n': 2, 'plantel': 1, 'aficion': .2},
    'humilde': {'n': 1, 'plantel': 1, 'aficion': .2},
    'diplomatico': {'directiva': 1, 'plantel': 1},
    'provocador': {'n': 2, 'aficion': .4, 'directiva': -1},
    'agresivo': {'n': -1, 'directiva': 1},
    'ironico': {'n': 1, 'aficion': .3},
    'evasivo': {'n': -1, 'aficion': -.2},
}
_RIVAL_BASE = {
    'diplomatico': {'directiva': 1, 'plantel': 1},
    'humilde': {'plantel': 1, 'aficion': .2},
    'motivador': {'plantel': 2, 'aficion': .2},
    'provocador': {'aficion': .4, 'directiva': -1},
    'agresivo': {'plantel': 1, 'aficion': .3, 'directiva': -1},
    'ironico': {'aficion': .3},
    'evasivo': {'aficion': -.2},
}

EFECTOS = {
    'titular_flojo': dict(_MAL_BASE),
    'estrella_apagada': {**_MAL_BASE, 'elogioso': {'n': 3, 'aficion': -.5}, 'agresivo': {'n': -3, 'aficion': .4, 'directiva': 1}},
    'goleador_seco': {**_MAL_BASE, 'elogioso': {'n': 3, 'aficion': -.4}, 'motivador': {'n': 2, 'aficion': -.2}},
    'capitan_flojo': {**_MAL_BASE, 'agresivo': {'n': -3, 'plantel': -1, 'aficion': .3, 'directiva': 1},
                      'elogioso': {'n': 3, 'plantel': 1, 'aficion': -.4}},
    'veterano_acabado': {**_MAL_BASE, 'humilde': {'n': 1, 'aficion': .3}, 'provocador': {'n': -2, 'aficion': .3}},
    'joven_quemado': {
        'elogioso': {'n': 3, 'aficion': -.2},
        'motivador': {'n': 3, 'plantel': 1},
        'humilde': {'n': 2, 'aficion': .4},
        'diplomatico': {'n': 1, 'directiva': 1},
        'provocador': {'n': -3, 'aficion': -.2},
        'agresivo': {'n': -3, 'aficion': -.2, 'directiva': 1},
        'ironico': {'n': -2, 'aficion': .2},
        'evasivo': {'aficion': -.2},
    },
    'portero_dudoso': {**_MAL_BASE, 'elogioso': {'n': 3, 'aficion': -.4}, 'agresivo': {'n': -3, 'aficion': .4}},
    'fichaje_caro_flojo': {**_MAL_BASE, 'elogioso': {'n': 3, 'aficion': -.4}, 'agresivo': {'n': -3, 'directiva': 1, 'aficion': .3}},
    'silbado': {**_MAL_BASE, 'elogioso': {'n': 3, 'aficion': -.5}, 'motivador': {'n': 2, 'aficion': -.3},
                'humilde': {'n': 1, 'aficion': .4}},
    'banco_mejor': {
        'elogioso': {'n': 2, 'otro': -2, 'aficion': -.4},
        'motivador': {'n': 2, 'otro': -1, 'aficion': -.2},
        'humilde': {'n': -1, 'otro': 3, 'aficion': .4},
        'diplomatico': {'otro': 1, 'directiva': 1},
        'provocador': {'n': -2, 'otro': 3, 'aficion': .4},
        'agresivo': {'n': -3, 'otro': 2, 'aficion': .3, 'directiva': 1},
        'ironico': {'otro': -1, 'aficion': .2},
        'evasivo': {'otro': -1, 'aficion': -.3},
    },
    'imparable': dict(_BIEN_BASE),
    'goleador_en_racha': dict(_BIEN_BASE),
    'joven_explota': {**_BIEN_BASE, 'motivador': {'n': 3, 'plantel': 1, 'aficion': .3}},
    'portero_muro': {**_BIEN_BASE, 'motivador': {'n': 2, 'plantel': 1, 'aficion': .3}},
    'suplente_pide_sitio': {
        'elogioso': {'n': 3, 'otro': -1, 'aficion': .3},
        'motivador': {'n': 2, 'plantel': 1, 'aficion': .2},
        'humilde': {'n': 2, 'aficion': .3},
        'diplomatico': {'n': 1, 'directiva': 1},
        'provocador': {'n': 2, 'otro': -2, 'aficion': .3},
        'agresivo': {'n': 1, 'otro': -2, 'directiva': 1},
        'ironico': {'n': 1, 'aficion': .3},
        'evasivo': {'n': -2, 'aficion': -.2},
    },
    'renacido': dict(_BIEN_BASE),
    'figura_rival_imparable': dict(_RIVAL_BASE),
    'figura_rival_apagada': dict(_RIVAL_BASE),
    'memoria_puso_titular': {
        'humilde': {'aficion': -.2, 'n': 1},
        'diplomatico': {'aficion': -.3},
        'motivador': {'n': 1, 'aficion': -.3},
        'provocador': {'aficion': -.5, 'directiva': -1},
        'agresivo': {'aficion': -.4, 'plantel': -1},
        'ironico': {'aficion': -.4},
        'evasivo': {'aficion': -.5},
    },
    'memoria_sento_titular': {
        'humilde': {'n': -1, 'aficion': -.2},
        'diplomatico': {'n': -1, 'aficion': -.3},
        'motivador': {'n': -1, 'aficion': -.3},
        'provocador': {'n': -2, 'aficion': -.4},
        'agresivo': {'n': -3, 'aficion': -.3},
        'ironico': {'n': -2, 'aficion': -.4},
        'evasivo': {'n': -2, 'aficion': -.4},
    },
}


# ════════════════════════════════════════════════════════════ lectura segura de datos reales
def _corto(nombre: str) -> str:
    """El apellido, como lo nombra un periodista."""
    texto = str(nombre or '').strip()
    return texto.split(' ', 1)[-1] if ' ' in texto else texto


def _nombre_completo(j) -> str:
    return str(getattr(j, 'nombre_completo', '') or f"{getattr(j, 'nombre', '')} {getattr(j, 'apellido', '')}".strip() or '?')


def _notas(j) -> list:
    """Notas recientes válidas (> 0) en orden cronológico, hasta las últimas 5."""
    try:
        brutas = getattr(j, 'notas_recientes', None) or []
        return [float(x) for x in brutas if x is not None and float(x) > 0][-5:]
    except (TypeError, ValueError) as error:
        logger.warning(f"prensa_rendimiento: notas inválidas en {getattr(j, 'apellido', '?')}: {error}")
        return []


def _racha_bajas(notas: list, umbral: float = NOTA_MALA) -> int:
    """Cuántas notas seguidas al final están por debajo de `umbral`."""
    cuenta = 0
    for valor in reversed(notas):
        if valor < umbral:
            cuenta += 1
        else:
            break
    return cuenta


def _racha_altas(notas: list, umbral: float = NOTA_BUENA) -> int:
    """Cuántas notas seguidas al final son mayores o iguales a `umbral`."""
    cuenta = 0
    for valor in reversed(notas):
        if valor >= umbral:
            cuenta += 1
        else:
            break
    return cuenta


def _promedio_ultimas(notas: list, cantidad: int = 3) -> float:
    trozo = notas[-cantidad:] if notas else []
    return sum(trozo) / len(trozo) if trozo else 0.0


def _sano(j, modo=None) -> bool:
    """True si el jugador no está lesionado ni sancionado."""
    try:
        from alpha_football import sanciones
        return int(getattr(j, 'lesion_dias', 0) or 0) <= 0 and not sanciones.sancionado(j, modo)
    except (TypeError, ValueError):
        return True


def _titulares(equipo) -> list:
    """Once titular efectivo: respeta alineacion_activa si existe, o cae al mejor once."""
    if equipo is None:
        return []
    jugadores = list(getattr(equipo, 'jugadores', None) or [])
    if not jugadores:
        return []
    try:
        alin = getattr(equipo, 'alineacion_activa', None)
        if alin is not None and getattr(alin, 'titulares', None):
            ids_vistos, once = set(), []
            for idx in alin.titulares:
                if isinstance(idx, int) and 0 <= idx < len(jugadores):
                    cand = jugadores[idx]
                    if cand.id not in ids_vistos:
                        ids_vistos.add(cand.id)
                        once.append(cand)
            if once:
                return once
    except Exception as error:
        logger.warning(f"prensa_rendimiento: no se pudo leer alineacion_activa: {error}")
    try:
        from alpha_football.engine import _once_titular
        return list(_once_titular(equipo) or [])
    except Exception as error:
        logger.warning(f"prensa_rendimiento: respaldo de titulares falló: {error}")
        return jugadores[:11]


def _precio_fichaje(estado: dict, mi_nombre: str, nombre_completo: str) -> int:
    """Monto más reciente pagado por el club al fichar a `nombre_completo`, o 0 si no consta."""
    try:
        pases = (estado.get('datos_carrera') or {}).get('historial_pases') or []
        for h in reversed(pases):
            if not isinstance(h, dict) or h.get('cantera'):
                continue
            if h.get('a') == mi_nombre and h.get('jugador') == nombre_completo:
                monto = int(h.get('monto', 0) or 0)
                if monto > 0:
                    return monto
    except Exception as error:
        logger.warning(f"prensa_rendimiento: no se pudo leer historial_pases: {error}")
    return 0


def _dinero(monto: int) -> str:
    try:
        from alpha_football.negociacion import _dinero as fmt_dinero
        return fmt_dinero(int(monto))
    except Exception as error:
        logger.warning(f"prensa_rendimiento: no se pudo formatear monto {monto}: {error}")
        return f"${int(monto):,}"


def _jornada_abs(estado: dict) -> int:
    try:
        from alpha_football.noticias_gen import _jornada_abs as jabs
        return int(jabs(estado))
    except Exception:
        return int(estado.get('temporada', 1) or 1) * 22


def _memoria(pr: dict) -> dict:
    """Estructura JSON segura dentro de datos_carrera['prensa']['rendimiento']."""
    mem = pr.get('rendimiento')
    if not isinstance(mem, dict):
        mem = pr['rendimiento'] = {}
    if not isinstance(mem.get('turno'), int) or mem.get('turno', 0) < 0:
        mem['turno'] = 0
    if not isinstance(mem.get('por_jugador'), dict):
        mem['por_jugador'] = {}         # {clave_jugador: ultimo_turno}
    if not isinstance(mem.get('usadas'), dict):
        mem['usadas'] = {}              # {tema: [indices usados]}
    if not isinstance(mem.get('ruedas'), dict):
        mem['ruedas'] = {}              # {rueda: dict resumen o None}
    if not isinstance(mem.get('promesas_banco'), dict):
        mem['promesas_banco'] = {}      # {str(jugador_id): {tipo, nombre, n, rueda, partido_clave, fase, cobrada}}
    return mem


def _sensible(j) -> bool:
    """Polémicos o jóvenes (<= 21) acusan más fuerte que los señalen en público."""
    if j is None:
        return False
    return getattr(j, 'personalidad', '') == 'polemico' or int(getattr(j, 'edad', 25) or 25) <= EDAD_JOVEN


def _penalizacion_extra(j) -> int:
    """Bajada extra de moral cuando se señala en público a un polémico o a un joven."""
    if j is None:
        return 0
    extra = 0
    if getattr(j, 'personalidad', '') == 'polemico':
        extra -= 1
    if int(getattr(j, 'edad', 25) or 25) <= EDAD_JOVEN:
        extra -= 1
    return extra


def _es_caro(estado: dict, mi, monto: int) -> bool:
    """True si el fichaje fue caro para el tamaño del plantel o supera el piso global."""
    if monto <= 0:
        return False
    if monto >= MONTO_CARO_MIN:
        return True
    valores = [int(getattr(x, 'valor', 0) or 0) for x in getattr(mi, 'jugadores', None) or [] if int(getattr(x, 'valor', 0) or 0) > 0]
    promedio = (sum(valores) / len(valores)) if valores else 0
    return promedio > 0 and monto >= max(1_500_000, int(promedio * 1.5))


def _mejor_suplente(mi, titular, titulares_ids: set):
    """El mejor suplente sano del mismo puesto (o misma posición) con >= 2 notas recientes."""
    puesto_tit = puesto_de(titular)
    pos_tit = getattr(titular, 'posicion', '')
    mismo_puesto, misma_pos = [], []
    for cand in getattr(mi, 'jugadores', None) or []:
        if cand.id == titular.id or cand.id in titulares_ids or not _sano(cand):
            continue
        notas_c = _notas(cand)
        if len(notas_c) < 2:
            continue
        prom = _promedio_ultimas(notas_c, 3)
        if puesto_de(cand) == puesto_tit:
            mismo_puesto.append((prom, int(getattr(cand, 'overall', 0) or 0), cand, notas_c))
        elif getattr(cand, 'posicion', '') == pos_tit:
            misma_pos.append((prom, int(getattr(cand, 'overall', 0) or 0), cand, notas_c))
    lista = mismo_puesto or misma_pos
    if not lista:
        return None, 0.0
    lista.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return lista[0][2], lista[0][0]


def _titular_del_puesto(mi, suplente, titulares: list):
    """El titular del mismo puesto o posición de un suplente (para reacciones del compañero)."""
    puesto_s = puesto_de(suplente)
    pos_s = getattr(suplente, 'posicion', '')
    for t in titulares:
        if t.id != suplente.id and puesto_de(t) == puesto_s:
            return t
    for t in titulares:
        if t.id != suplente.id and getattr(t, 'posicion', '') == pos_s:
            return t
    return None


# ════════════════════════════════════════════════════════════ detección de casos reales
def anotar_bajas(estado: dict, partido_clave: str, modo: str) -> None:
    pr = (estado.get('datos_carrera') or {}).get('prensa') or {}
    rend = pr.get('rendimiento') if isinstance(pr, dict) else None
    promesas = rend.get('promesas_banco') if isinstance(rend, dict) else None
    if not isinstance(promesas, dict) or not promesas:
        return
    for j in getattr(estado.get('mi_equipo'), 'jugadores', []):
        reg = promesas.get(str(j.id))
        if isinstance(reg, dict) and not reg.get('cobrada') and not _sano(j, modo):
            reg['baja_partido'] = partido_clave


def evaluar_promesas(estado: dict, partido_clave: str) -> None:
    pr = (estado.get('datos_carrera') or {}).get('prensa') or {}
    rend = pr.get('rendimiento') if isinstance(pr, dict) else None
    if isinstance(rend, dict) and isinstance(rend.get('promesas_banco'), dict):
        _asuntos_memoria(estado, estado.get('mi_equipo'), pr, f"{partido_clave}:post", 'post')


def _titulares_post(estado: dict, mi) -> Optional[set]:
    pp = estado.get('postpartido') or {}
    equipos = pp.get('equipos') or ()
    if mi not in equipos:
        return None
    filas = pp.get('filas_l' if equipos[0] is mi else 'filas_v') or []
    return {f['nombre'] for f in filas if f.get('entro') is None} if filas else None


def _asuntos_memoria(estado: dict, mi, pr: Optional[dict], rueda: str, fase: str) -> list:
    """Revisa promesas de banquillo/titularidad pendientes y detecta contradicciones en el siguiente partido."""
    if fase != 'post' or not isinstance(pr, dict) or mi is None:
        return []
    mem = _memoria(pr)
    promesas = mem['promesas_banco']
    if not promesas:
        return []
    partido_clave = rueda.rsplit(':', 1)[0] if ':' in rueda else rueda
    plantel = {str(j.id): j for j in getattr(mi, 'jugadores', None) or []}
    pp = estado.get('postpartido') or {}
    titulares_nombres = _titulares_post(estado, mi)
    if titulares_nombres is None:
        return []
    out = []
    for jid, reg in list(promesas.items()):
        if not isinstance(reg, dict) or reg.get('cobrada'):
            continue
        if reg.get('rueda') == rueda:
            continue                                # nunca se cobra en la misma rueda en que se prometió
        # Si se prometió en postpartido del partido X, esperar a otro partido; si en previa de X, vale post de X u otro partido
        mismo_partido = bool(reg.get('partido_clave')) and reg.get('partido_clave') == partido_clave
        if mismo_partido and (reg.get('fase') == 'post' or fase == 'pre'):
            continue
        j = plantel.get(str(jid))
        if j is None or (reg.get('nombre') and reg['nombre'] != _nombre_completo(j)):
            reg['cobrada'] = True
            continue
        es_tit = _nombre_completo(j) in titulares_nombres
        tipo = reg.get('tipo')
        if not reg.get('incumplida'):
            if not es_tit and (not _sano(j, pp.get('modo') or estado.get('match_mode')) or
                               reg.get('baja_partido') == partido_clave):
                reg['cobrada'] = True               # lesión o sanción justifica el cambio
                continue
            if (tipo == 'va_banco' and es_tit) or (tipo == 'sigue_titular' and not es_tit):
                reg['incumplida'] = True
            else:
                reg['cobrada'] = True
                continue
        if tipo == 'va_banco':
            out.append({
                'clave': f"mem|puso|{jid}|{reg.get('rueda', '')}",
                'tema': 'memoria_puso_titular',
                'datos': {'n': _corto(_nombre_completo(j))},
                'n_id': j.id, 'otro_id': None, 'jugador_clave': f"m:{j.id}",
                'n_sensible': _sensible(j), 'es_memoria': True, 'promesa_jid': str(jid),
                'prioridad': PRIORIDAD['memoria_puso_titular'],
            })
        elif tipo == 'sigue_titular':
            out.append({
                'clave': f"mem|sento|{jid}|{reg.get('rueda', '')}",
                'tema': 'memoria_sento_titular',
                'datos': {'n': _corto(_nombre_completo(j))},
                'n_id': j.id, 'otro_id': None, 'jugador_clave': f"m:{j.id}",
                'n_sensible': _sensible(j), 'es_memoria': True, 'promesa_jid': str(jid),
                'prioridad': PRIORIDAD['memoria_sento_titular'],
            })
    return out


def asuntos(estado: dict, fase: str = 'pre', rival=None, pr: Optional[dict] = None, rueda: str = '') -> list:
    """Casos de rendimiento detectados hoy con datos reales, ordenados por prioridad.
    Cada elemento: {'clave', 'tema', 'datos', 'n_id', 'otro_id', 'jugador_clave', 'n_sensible', 'es_memoria', 'prioridad'}."""
    mi = estado.get('mi_equipo')
    if mi is None or not getattr(mi, 'jugadores', None):
        return []
    jugadores = list(mi.jugadores)
    titulares = _titulares(mi)
    if fase == 'post':
        inicio = _titulares_post(estado, mi)
        if inicio is not None:
            titulares = [j for j in jugadores if _nombre_completo(j) in inicio]
    titulares_ids = {j.id for j in titulares}
    cap = capitan.de(mi)
    cap_id = getattr(cap, 'id', None) or getattr(mi, 'capitan', 0)
    top3_ovr = sorted((int(getattr(x, 'overall', 0) or 0) for x in jugadores), reverse=True)[:3]
    corte_top = top3_ovr[-1] if top3_ovr else 99
    mi_pj = int(getattr(mi, 'pj', 0) or 0)
    rival_nombre = getattr(rival, 'nombre', '') if rival is not None else ''
    ap = estatus._apuntes(estado)
    out = []
    vistos = set()

    def agregar(tema: str, j, clave_j: str, datos: dict, n_id=None, otro_id=None, extra_prio: int = 0) -> None:
        llave_unica = (tema, clave_j)
        if llave_unica in vistos:
            return
        vistos.add(llave_unica)
        limpios = {k: str(v) for k, v in datos.items() if v not in (None, '')}
        out.append({
            'clave': f"{tema}|{clave_j}",
            'tema': tema,
            'datos': limpios,
            'n_id': n_id,
            'otro_id': otro_id,
            'jugador_clave': clave_j,
            'n_sensible': _sensible(j) if n_id is not None else False,
            'es_memoria': False,
            'prioridad': PRIORIDAD.get(tema, 50) + extra_prio,
        })

    # 0. Memoria del banquillo (siempre con prioridad máxima)
    if fase == 'post' and pr is not None and rueda:
        out.extend(_asuntos_memoria(estado, mi, pr, rueda, fase))

    # 1. Jugadores de tu plantel (solo con >= 2 notas recientes reales y sanos)
    for j in jugadores:
        if not _sano(j, estado.get('match_mode')):
            continue
        notas = _notas(j)
        if len(notas) < 2:
            continue
        es_tit = j.id in titulares_ids
        bajas = _racha_bajas(notas, NOTA_MALA)
        altas = _racha_altas(notas, NOTA_BUENA)
        prom_rec = _promedio_ultimas(notas, min(3, len(notas)))
        pj = int(getattr(j, 'partidos_jugados', 0) or 0)
        goles = int(getattr(j, 'goles', 0) or 0)
        edad = int(getattr(j, 'edad', 25) or 25)
        ovr = int(getattr(j, 'overall', 0) or 0)
        pos = getattr(j, 'posicion', '')
        nombre = _nombre_completo(j)
        corto = _corto(nombre)
        clave_j = f"m:{j.id}"
        base = {'n': corto, 'nota': f"{prom_rec:.1f}", 'edad': edad}
        if pj > 0:
            base['partidos'] = pj
        if goles > 0:
            base['goles'] = goles
        if rival_nombre:
            base['rival'] = rival_nombre

        # --- CASOS MAL (dos o más notas seguidas bajas) ---
        if es_tit and bajas >= 2:
            extra_severo = 3 if (bajas >= 3 or prom_rec < NOTA_MUY_MALA) else 0
            fama_j = estatus.fama(j, mi, estado, ap)
            carino_j = estatus.carino(j, mi, estado, _fama=fama_j, _capitan=cap, ap=ap)
            monto = _precio_fichaje(estado, mi.nombre, nombre)

            if _es_caro(estado, mi, monto):
                agregar('fichaje_caro_flojo', j, clave_j, {**base, 'precio': _dinero(monto)}, j.id, None, extra_severo)
            if j.id == cap_id:
                agregar('capitan_flojo', j, clave_j, base, j.id, None, extra_severo)
            if carino_j <= CARINO_SILBADO:
                agregar('silbado', j, clave_j, base, j.id, None, extra_severo)
            if pos == 'POR':
                agregar('portero_dudoso', j, clave_j, base, j.id, None, extra_severo)
            if fama_j >= FAMA_ESTRELLA or (ovr >= corte_top and ovr >= 74):
                agregar('estrella_apagada', j, clave_j, base, j.id, None, extra_severo)
            if edad >= EDAD_VETERANO:
                agregar('veterano_acabado', j, clave_j, base, j.id, None, extra_severo)
            if edad <= EDAD_JOVEN:
                agregar('joven_quemado', j, clave_j, base, j.id, None, extra_severo)
            agregar('titular_flojo', j, clave_j, base, j.id, None, extra_severo)

        # Goleador seco: DEL con partidos sin gol y >= 2 notas recientes sin brillar
        if es_tit and pos == 'DEL' and pj >= MIN_PARTIDOS_SECO and goles == 0 and all(x < 6.4 for x in notas[-2:]):
            agregar('goleador_seco', j, clave_j, {**base, 'partidos': pj}, j.id, None, 2 if pj >= 7 else 0)

        # Comparación banco_mejor: titular flojo (2+ notas < 6.0) y suplente sano del puesto rindiendo mucho mejor
        if es_tit and _racha_bajas(notas, 6.0) >= 2:
            sup, prom_sup = _mejor_suplente(mi, j, titulares_ids)
            if sup is not None and prom_sup >= 6.8 and prom_sup >= prom_rec + 0.8:
                agregar('banco_mejor', j, clave_j,
                        {**base, 'suplente': _corto(_nombre_completo(sup))},
                        j.id, sup.id, 3 if prom_sup - prom_rec >= 1.2 else 0)

        # --- CASOS BIEN (dos o más notas seguidas buenas) ---
        en_imparable = forma.en_racha(j) or _racha_altas(notas, NOTA_IMPARABLE) >= 3 or _racha_altas(notas, 7.8) >= 2
        if en_imparable and altas >= 2:
            agregar('imparable', j, clave_j, base, j.id, None, 4 if forma.en_racha(j) else 0)

        # Renacido: venía mal (al menos 2 notas < 5.95 antes) y encadenó 2+ notas >= 7.0
        if len(notas) >= 4 and _racha_altas(notas, 7.0) >= 2 and sum(1 for x in notas[:-2] if x < 5.95) >= 2:
            agregar('renacido', j, clave_j, base, j.id, None)

        # Goleador en racha: buenos goles por partido y >= 2 notas seguidas >= 7.0
        if goles >= MIN_GOLES_RACHA and pj >= 2 and (goles / pj) >= 0.6 and _racha_altas(notas, 7.0) >= 2:
            agregar('goleador_en_racha', j, clave_j, {**base, 'goles': goles, 'partidos': pj}, j.id, None)

        # Portero muro: POR con >= 2 notas seguidas altas
        if pos == 'POR' and (_racha_altas(notas, NOTA_BUENA) >= 2 or (_racha_altas(notas, 6.9) >= 2 and int(getattr(j, 'porterias_cero', 0) or 0) >= 2)):
            agregar('portero_muro', j, clave_j, base, j.id, None)

        # Joven que explota: <= 21 años con >= 2 notas seguidas altas
        if edad <= EDAD_JOVEN and altas >= 2:
            agregar('joven_explota', j, clave_j, base, j.id, None)

        # Suplente pide sitio: no titular, juega poco y rinde alto en >= 2 notas seguidas
        juega_poco = (mi_pj == 0 and pj <= 4) or (mi_pj > 0 and pj <= max(3, int(mi_pj * 0.6)))
        if not es_tit and juega_poco and _racha_altas(notas, 7.0) >= 2:
            tit_puesto = _titular_del_puesto(mi, j, titulares)
            agregar('suplente_pide_sitio', j, clave_j,
                    {**base, 'partidos': max(pj, len(notas))},
                    j.id, getattr(tit_puesto, 'id', None))

    # 2. Figuras del rival (SOLO en la previa)
    if fase == 'pre' and rival is not None and getattr(rival, 'jugadores', None):
        riv_jugs = list(rival.jugadores)
        top_riv = sorted((int(getattr(x, 'overall', 0) or 0) for x in riv_jugs), reverse=True)[:4]
        corte_riv = top_riv[-1] if top_riv else 99
        for j in riv_jugs:
            if not _sano(j):
                continue
            notas = _notas(j)
            if len(notas) < 2:
                continue
            fama_r = estatus.fama(j, rival, estado, ap)
            es_figura = int(getattr(j, 'overall', 0) or 0) >= corte_riv or fama_r >= 60
            if not es_figura:
                continue
            prom_rec = _promedio_ultimas(notas, min(3, len(notas)))
            datos_r = {'n': _corto(_nombre_completo(j)), 'rival': rival.nombre, 'nota': f"{prom_rec:.1f}"}
            clave_r = f"r:{getattr(rival, 'id', '?')}:{j.id}"
            if forma.en_racha(j) or _racha_altas(notas, 7.5) >= 2 or _racha_altas(notas, 7.2) >= 3:
                agregar('figura_rival_imparable', j, clave_r, datos_r, None, None)
            elif _racha_bajas(notas, NOTA_MALA) >= 2:
                agregar('figura_rival_apagada', j, clave_r, datos_r, None, None)

    out.sort(key=lambda a: a['prioridad'], reverse=True)
    return out


# ════════════════════════════════════════════════════════════ elegir la pregunta de la rueda
def _armar_dict_pregunta(tema: str, indice: int, marcas: dict, meta: dict) -> Optional[dict]:
    """Formatea la pregunta `BANCO[tema][indice]` con `marcas` y devuelve el dict listo para prensa_efectos."""
    grupo = BANCO.get(tema)
    if not grupo or not (0 <= indice < len(grupo)):
        return None
    texto_t, resps_t, *promesas = grupo[indice]
    try:
        texto = texto_t.format(**marcas)
        respuestas = {k: v.format(**marcas) for k, v in resps_t.items()}
    except KeyError:
        return None
    propio = meta.get('n_id') is not None
    return {
        'texto': texto,
        'respuestas': respuestas,
        'usa_jugador': False,
        'de': {'jugador': marcas.get('n', ''), 'jugador_id': meta['n_id']} if propio else {},
        'rendimiento': {
            'tema': tema,
            'n_id': meta.get('n_id'),
            'otro_id': meta.get('otro_id'),
            'n': marcas.get('n', ''),
            'otro': marcas.get('suplente', ''),
            'n_sensible': bool(meta.get('n_sensible', False)),
            'rueda': meta.get('rueda', ''),
            'partido_clave': meta.get('partido_clave', ''),
            'fase': meta.get('fase', 'pre'),
            'promesa_jid': meta.get('promesa_jid', ''),
            'promesas': promesas[0] if promesas else {},
        },
    }


def _elegir_indice(tema: str, marcas: dict, usadas: dict, azar: random.Random) -> Optional[int]:
    """Escoge una pregunta del tema que quepa con `marcas` sin repetir mientras haya otras sin salir."""
    grupo = BANCO.get(tema) or []
    validos = []
    for idx, entrada in enumerate(grupo):
        texto_t, resps_t = entrada[:2]
        try:
            texto_t.format(**marcas)
            for v in resps_t.values():
                v.format(**marcas)
            validos.append(idx)
        except KeyError:
            continue
    if not validos:
        return None
    previas = [i for i in (usadas.get(tema) or []) if isinstance(i, int)]
    frescas = [i for i in validos if i not in previas]
    if not frescas:
        previas = []
        frescas = validos
    elegido = azar.choice(frescas)
    usadas[tema] = previas + [elegido]
    return elegido


def pregunta(estado: dict, pr: dict, rueda: str, club: str, fase: str = 'pre', rival=None) -> Optional[dict]:
    """La pregunta de rendimiento de esta rueda (determinista para la misma rueda), o None.
    Sale en ~45 % de las ruedas que tienen algún caso; la memoria del banquillo siempre sale y ignora enfriamiento."""
    try:
        mem = _memoria(pr)
        # Si esta rueda ya se resolvió antes, devolvemos exactamente lo mismo
        if rueda in mem['ruedas']:
            guardada = mem['ruedas'][rueda]
            if not isinstance(guardada, dict):
                return None
            return _armar_dict_pregunta(guardada['tema'], guardada['indice'], guardada['marcas'], guardada['meta'])

        turno = mem['turno'] + 1
        mem['turno'] = turno
        cands = asuntos(estado, fase=fase, rival=rival, pr=pr, rueda=rueda)
        memorias = [a for a in cands if a.get('es_memoria')]
        azar = random.Random(f"{rueda}|rendimiento")

        elegido = None
        if memorias:
            elegido = memorias[0]
        else:
            por_j = mem['por_jugador']
            disponibles = [
                a for a in cands
                if turno - int(por_j.get(a['jugador_clave'], -1000)) >= ENFRIAMIENTO_JUGADOR
            ]
            if disponibles and azar.random() < PROB_RUEDA:
                # Entre los disponibles, priorizamos los casos fuertes dando variedad cuando hay varios temas
                usadas = mem['usadas']
                orden = sorted(
                    disponibles,
                    key=lambda a: (len(usadas.get(a['tema']) or []), -a['prioridad'], azar.random()),
                )
                # Tomamos del pelotón de cabeza (hasta 4 mejores) para no encallarnos en un único tema
                top_prio = max(a['prioridad'] for a in disponibles)
                fuerte = [a for a in orden if a['prioridad'] >= top_prio - 12][:4] or orden[:3]
                elegido = azar.choice(fuerte)

        if elegido is None:
            mem['ruedas'][rueda] = None
            for vieja in list(mem['ruedas'])[:-RECUERDA_RUEDAS]:
                del mem['ruedas'][vieja]
            return None

        marcas = {**elegido['datos'], 'club': club}
        indice = _elegir_indice(elegido['tema'], marcas, mem['usadas'], azar)
        if indice is None:
            mem['ruedas'][rueda] = None
            return None

        partido_clave = rueda.rsplit(':', 1)[0] if ':' in rueda else rueda
        meta = {
            'n_id': elegido.get('n_id'),
            'otro_id': elegido.get('otro_id'),
            'n_sensible': elegido.get('n_sensible', False),
            'rueda': rueda,
            'partido_clave': partido_clave,
            'fase': fase,
            'promesa_jid': elegido.get('promesa_jid', ''),
        }
        q = _armar_dict_pregunta(elegido['tema'], indice, marcas, meta)
        if q is None:
            mem['ruedas'][rueda] = None
            return None

        if not elegido.get('es_memoria'):
            mem['por_jugador'][elegido['jugador_clave']] = turno
            for viejo in list(mem['por_jugador'])[:-RECUERDA_JUGADORES]:
                del mem['por_jugador'][viejo]
        mem['ruedas'][rueda] = {'tema': elegido['tema'], 'indice': indice, 'marcas': marcas, 'meta': meta}
        for vieja in list(mem['ruedas'])[:-RECUERDA_RUEDAS]:
            del mem['ruedas'][vieja]
        return q
    except Exception as error:
        logger.error(f"prensa_rendimiento: no se pudo armar la pregunta: {error}", exc_info=True)
        return None


# ════════════════════════════════════════════════════════════ efectos y pista
def aplicar(estado: dict, conf: dict, tono: str, moral, popularidad, confianza) -> tuple:
    """Aplica efectos reales de rendimiento respetando los topes de `moral`, `popularidad` y `confianza`.
    Devuelve (textos, aficion, directiva)."""
    r = (conf.get('pregunta') or {}).get('rendimiento')
    if not isinstance(r, dict):
        return [], 0.0, 0
    mi = estado.get('mi_equipo')
    plantel = list(getattr(mi, 'jugadores', None) or [])
    mueve = EFECTOS.get(r.get('tema', ''), {}).get(tono, {})
    textos, aficion, directiva = [], 0.0, 0

    # Jugador principal (n): señalarlo en público golpea más al polémico y al joven
    j_n = next((x for x in plantel if x.id == r.get('n_id')), None) if r.get('n_id') is not None else None
    if j_n is not None and mueve.get('n'):
        delta_n = int(mueve['n'])
        extra = _penalizacion_extra(j_n) if delta_n < 0 else 0
        real = moral(conf, j_n, delta_n + extra)
        if real:
            corto = _corto(_nombre_completo(j_n))
            if real > 0:
                textos.append(f"{corto} agradece el respaldo")
            elif extra < 0:
                textos.append(f"{corto} lo toma muy mal")
            else:
                textos.append(f"{corto} se molesta por el señalamiento")

    # Suplente o titular competidor (otro)
    j_otro = next((x for x in plantel if x.id == r.get('otro_id')), None) if r.get('otro_id') is not None else None
    if j_otro is not None and mueve.get('otro'):
        real_o = moral(conf, j_otro, int(mueve['otro']))
        if real_o:
            corto_o = _corto(_nombre_completo(j_otro))
            textos.append(f"{corto_o} {'se ilusiona con jugar' if real_o > 0 else 'se enfría con tus palabras'}")

    # Plantel entero
    if mueve.get('plantel'):
        cambios_p = [moral(conf, j, int(mueve['plantel'])) for j in plantel]
        if any(cambios_p):
            textos.append("El vestuario respalda tus palabras" if mueve['plantel'] > 0 else "El vestuario no lo toma bien")

    # Afición y directiva
    if mueve.get('aficion'):
        aficion = popularidad(estado, float(mueve['aficion']), conf)
        if aficion:
            textos.append("A la afición le gusta la respuesta" if aficion > 0 else "A la afición no le convence la respuesta")
    if mueve.get('directiva'):
        directiva = confianza(estado, int(mueve['directiva']), conf)
        if directiva:
            textos.append("La directiva respalda tu firmeza" if directiva > 0 else "A la directiva no le gusta ese tono")

    # Memoria del banquillo: anotar promesa o marcar la contradicción como ya cobrada
    try:
        from alpha_football.prensa_efectos import _datos
        mem = _memoria(_datos(estado))
        tema = r.get('tema', '')
        if tema in TEMAS_MEMORIA:
            pjid = str(r.get('promesa_jid') or r.get('n_id') or '')
            reg = mem['promesas_banco'].get(pjid)
            if isinstance(reg, dict):
                reg['cobrada'] = True
        elif tema in TEMAS_MAL and j_n is not None:
            frase = ((conf.get('pregunta') or {}).get('respuestas') or {}).get(tono, '')
            tipo_mem = (r.get('promesas') or {}).get(tono, '')
            if tipo_mem:
                rueda_actual = r.get('rueda') or f"{conf.get('clave', '')}:{conf.get('fase', 'pre')}"
                partido_clave = r.get('partido_clave') or str(conf.get('clave', ''))
                mem['promesas_banco'][str(j_n.id)] = {
                    'jugador_id': j_n.id,
                    'nombre': _nombre_completo(j_n),
                    'n': _corto(_nombre_completo(j_n)),
                    'tipo': tipo_mem,
                    'frase': frase,
                    'rueda': rueda_actual,
                    'partido_clave': partido_clave,
                    'fase': r.get('fase') or conf.get('fase', 'pre'),
                    'jornada_abs': _jornada_abs(estado),
                    'cobrada': False,
                }
                for viejo in list(mem['promesas_banco'])[:-MAX_PROMESAS_BANCO]:
                    del mem['promesas_banco'][viejo]
                corto = _corto(_nombre_completo(j_n))
                textos.append(
                    f"La prensa anota que {corto} va al banco"
                    if tipo_mem == 'va_banco' else
                    f"La prensa anota que {corto} sigue titular"
                )
    except Exception as error:
        logger.error(f"prensa_rendimiento: no se pudo guardar memoria del banquillo: {error}")

    return textos, aficion, directiva


def _recortar_aviso(texto: str, maximo: int = 40) -> str:
    """Garantiza que cada aviso quepa en 40 caracteres sin cifras."""
    if len(texto) <= maximo:
        return texto
    return texto[:maximo].rstrip()


def pista(conf: dict, tono: str) -> list:
    """Hasta dos avisos cortos (<= 40 caracteres, sin números) alineados con `aplicar`, riesgos primero."""
    r = (conf.get('pregunta') or {}).get('rendimiento')
    if not isinstance(r, dict):
        return []
    tema = r.get('tema', '')
    mueve = EFECTOS.get(tema, {}).get(tono, {})
    n = mueve.get('n', 0) if r.get('n_id') is not None else 0
    otro = mueve.get('otro', 0) if r.get('otro_id') is not None else 0
    plantel = mueve.get('plantel', 0)
    aficion = mueve.get('aficion', 0)
    directiva = mueve.get('directiva', 0)
    nombre_n = str(r.get('n') or 'el jugador')[:16]
    sensible = bool(r.get('n_sensible', False))
    prom_banco = (r.get('promesas') or {}).get(tono, '') if r.get('n_id') is not None else ''

    aviso_n_mal = f"Riesgo: golpea fuerte a {nombre_n}" if sensible else f"Riesgo: molesta a {nombre_n}"
    avisos = [
        (n < 0, _recortar_aviso(aviso_n_mal)),
        (otro < 0, "Riesgo: molesta al del puesto"),
        (plantel < 0, "Riesgo: desanima al plantel"),
        (directiva < 0, "Riesgo: molesta a la directiva"),
        (aficion < 0, "Riesgo: molesta a la afición"),
        (prom_banco == 'va_banco', "Prometes dejarlo en el banco"),
        (prom_banco == 'sigue_titular', "Prometes que siga titular"),
        (n > 0, _recortar_aviso(f"Sube la moral a {nombre_n}")),
        (otro > 0, "Anima al suplente del puesto"),
        (plantel > 0, "Anima al vestuario"),
        (directiva > 0, "Le gusta a la directiva"),
        (aficion > 0, "Le gusta a la afición"),
    ]
    return [texto for pasa, texto in avisos if pasa][:2]


# ════════════════════════════════════════════════════════════ noticias de jornada (casos fuertes)
def _memoria_noticias(estado: dict) -> dict:
    dc = estado.setdefault('datos_carrera', {})
    ng = dc.setdefault('noticias_gen', {})
    mem = ng.get('rendimiento')
    if not isinstance(mem, dict):
        mem = ng['rendimiento'] = {}
    if not isinstance(mem.get('activos'), list):
        mem['activos'] = []             # claves de casos fuertes que seguían activos en la última jornada
    if not isinstance(mem.get('avisados'), dict):
        mem['avisados'] = {}            # {clave: ultima jornada_abs en que se publicó}
    return mem


def _formato_notas(notas: list) -> str:
    return ", ".join(f"{x:.1f}" for x in notas[-3:])


def _evaluar_fuerte(estado: dict, eq, j, ap: dict, es_mio: bool) -> Optional[dict]:
    """Detecta si `j` está en un caso fuerte merecedor de noticia (None si no)."""
    if not _sano(j):
        return None
    notas = _notas(j)
    if len(notas) < 2:
        return None
    fama_j = estatus.fama(j, eq, estado, ap)
    if not es_mio and fama_j < FAMA_ESTRELLA and estatus.media_prensa(j) < 78:
        return None                     # de otros clubes, solo figuras conocidas de la liga
    prom = _promedio_ultimas(notas, min(3, len(notas)))
    pj = int(getattr(j, 'partidos_jugados', 0) or 0)
    goles = int(getattr(j, 'goles', 0) or 0)
    pos = getattr(j, 'posicion', '')
    bajas = _racha_bajas(notas, NOTA_MALA)
    bajas_graves = _racha_bajas(notas, 5.7)
    altas_top = _racha_altas(notas, NOTA_IMPARABLE)
    nombre = _nombre_completo(j)

    # 1. Imparable
    if forma.en_racha(j) or altas_top >= 3 or (_racha_altas(notas, 7.8) >= 2 and prom >= 7.85):
        goles_txt = f" y suma {goles} goles en {pj} partidos" if goles > 0 and pj > 0 else ""
        cuerpo = (
            f"{nombre} ({eq.nombre}) encadena notas de {_formato_notas(notas)} (media {prom:.1f}){goles_txt}. "
            "Está en un momento imparable y nadie encuentra cómo frenarlo."
        )
        return {
            'clave': f"{eq.id}:{j.id}:imparable", 'titular_clave': 'rendimiento_imparable',
            'tipo': 'racha', 'cuerpo': cuerpo, 'v': max(goles, len(notas)),
            'prioridad': 95, 'fama': fama_j, 'eq': eq, 'j': j, 'es_mio': es_mio,
        }

    # 2. Goleador en racha
    if goles >= 5 and pj >= 3 and (goles / pj) >= 0.75 and _racha_altas(notas, 7.2) >= 2:
        cuerpo = (
            f"{nombre} ({eq.nombre}) lleva {goles} goles en {pj} partidos y viene de notas de {_formato_notas(notas)}. "
            "Cada pelota que toca en el área termina en la red."
        )
        return {
            'clave': f"{eq.id}:{j.id}:goleador", 'titular_clave': 'rendimiento_goleador',
            'tipo': 'goleador', 'cuerpo': cuerpo, 'v': goles,
            'prioridad': 90, 'fama': fama_j, 'eq': eq, 'j': j, 'es_mio': es_mio,
        }

    # 3. Goleador seco fuerte
    if pos == 'DEL' and pj >= 6 and goles == 0 and all(x < 6.2 for x in notas[-2:]):
        cuerpo = (
            f"{nombre} ({eq.nombre}) acumula {pj} partidos sin marcar un gol y sus últimas notas ({_formato_notas(notas)}) "
            "reflejan la sequía. La hinchada espera que rompa el maleficio."
        )
        return {
            'clave': f"{eq.id}:{j.id}:seco", 'titular_clave': 'rendimiento_seco',
            'tipo': 'crisis', 'cuerpo': cuerpo, 'v': pj,
            'prioridad': 88, 'fama': fama_j, 'eq': eq, 'j': j, 'es_mio': es_mio,
        }

    # 4. Bajo rendimiento fuerte (racha mala marcada o estrella/figura desplomada)
    estrella = fama_j >= FAMA_ESTRELLA or int(getattr(j, 'overall', 0) or 0) >= 78
    if bajas_graves >= 3 or (bajas >= 2 and prom < NOTA_MUY_MALA) or (estrella and _racha_bajas(notas, 5.75) >= 2):
        cuerpo = (
            f"{nombre} ({eq.nombre}) enlaza notas de {_formato_notas(notas)} (media {prom:.1f}) y no encuentra su nivel. "
            "Las miradas apuntan a su bajo rendimiento y ya piden una reacción."
        )
        return {
            'clave': f"{eq.id}:{j.id}:mal", 'titular_clave': 'rendimiento_mal',
            'tipo': 'crisis', 'cuerpo': cuerpo, 'v': bajas,
            'prioridad': 86, 'fama': fama_j, 'eq': eq, 'j': j, 'es_mio': es_mio,
        }

    return None


def publicar_jornada(estado: dict, rng=None) -> int:
    """Publica como mucho una noticia por jornada cuando EMPIEZA un caso fuerte de rendimiento.
    Prioriza jugadores de tu equipo; si no hay ninguno nuevo, mira figuras conocidas de tu liga."""
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    if liga is None or mi is None:
        return 0
    try:
        mem = _memoria_noticias(estado)
        ja = _jornada_abs(estado)
        ap = estatus._apuntes(estado)
        activos_antes = set(mem['activos'])
        avisados = mem['avisados']
        actuales = {}

        # Revisar primero tu plantel y luego el resto de equipos de tu liga
        equipos = [mi] + [e for e in getattr(liga, 'equipos', None) or [] if e.id != mi.id]
        for eq in equipos:
            es_mio = eq.id == mi.id
            for j in getattr(eq, 'jugadores', None) or []:
                cand = _evaluar_fuerte(estado, eq, j, ap, es_mio)
                if cand is not None:
                    actuales[cand['clave']] = cand

        # Solo son nuevos los que NO estaban activos en la jornada anterior y cumplieron enfriamiento
        nuevos = [
            c for clave, c in actuales.items()
            if clave not in activos_antes and ja - int(avisados.get(clave, -10_000)) >= ENFRIAMIENTO_NOTICIA
        ]
        # Actualizamos los casos activos hoy (así si siguen igual la próxima fecha no repiten)
        mem['activos'] = list(actuales.keys())[-200:]
        if not nuevos:
            return 0

        nuevos.sort(key=lambda c: (not c['es_mio'], -c['prioridad'], -c['fama'], -int(getattr(c['j'], 'overall', 0) or 0)))
        elegido = nuevos[0]
        avisados[elegido['clave']] = ja
        for viejo in list(avisados)[:-200]:
            del avisados[viejo]

        j, eq = elegido['j'], elegido['eq']
        nombre = _nombre_completo(j)
        titular = T.elegir(
            estado, elegido['titular_clave'], j,
            cortos={'n': _corto(nombre), 'e': getattr(eq, 'corto', '') or eq.nombre[:14]},
            n=nombre, e=eq.nombre, v=elegido['v'],
        )
        clave_noticia = f"rend:{estado.get('temporada', 1)}:{ja}:{elegido['clave']}"
        importancia = 4 if (elegido['es_mio'] or elegido['fama'] >= 80 or int(getattr(j, 'overall', 0) or 0) >= 85) else 3
        N.publicar(estado, elegido['tipo'], titular, elegido['cuerpo'], importancia=importancia,
                   equipos=[eq], jugadores=[j], clave=clave_noticia)
        return 1
    except Exception as error:
        logger.error(f"prensa_rendimiento: no se pudo publicar noticia de rendimiento: {error}", exc_info=True)
        return 0
