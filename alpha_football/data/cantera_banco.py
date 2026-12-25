# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — BANCO DE TEXTOS Y REGLAS DE LA CANTERA (solo datos; los usa cantera_vida.py)

RASGOS   clave: (nombre, qué quiere decir, crece, nota, foco que le rinde, peso de susto)
         crece: media por jornada juvenil; nota: lo que suma a su nota; susto: cuánto se busca los problemas
SUCESOS  clave: {'titulo', 'texto', 'escena', 'si', 'opciones'}
         opción: {'t', 'r', 'ef'} o, si depende de la suerte, {'t', 'p', 'bien': (r, ef), 'mal': (r, ef)}
         efectos: ('animo', n) ('crece', media) ('saber', 0-1) ('todos', ánimo) ('plata', fracción de los ingresos)
                  ('contrato',) ('vender',) ('se_va',) ('mentor',) ('descanso',) ('otro', ánimo del segundo chico)
                  ('hermano',) ('doble',)
"""
from __future__ import annotations

RASGOS = {
    'lider': ("Líder", "Grita, ordena y hasta el árbitro le hace caso.", .010, .10, 'tactica', 0),
    'perezoso': ("Perezoso", "Trota solo si lo está mirando alguien.", -.030, -.05, 'descanso', 1),
    'sangre_fria': ("Sangre fría", "Patea penales con el pulso de un relojero.", .005, .15, 'definicion', 0),
    'tarde': ("Llega tarde", "Su despertador también es canterano: todavía no rinde.", -.015, 0, 'tactica', 3),
    'gimnasio': ("Rata de gimnasio", "Levanta pesas, bancas y al utilero.", .015, 0, 'fisico', 0),
    'casero': ("Muy de la casa", "Llama a la mamá en el entretiempo.", 0, 0, 'descanso', 2),
    'firulete': ("Firuletero", "Hace un caño aunque esté solo.", .005, .05, 'tecnica', 1),
    'callado': ("Callado", "Lleva un año aquí y nadie le conoce la voz.", .008, 0, 'tactica', 0),
    'cristal': ("De cristal", "Se resfría viendo partidos de invierno.", -.015, 0, 'fisico', 1),
    'vision': ("Ojo de halcón", "Ve el pase antes que el que lo va a recibir.", .010, .10, 'tactica', 0),
    'cabalero': ("Cabalero", "La misma media izquierda desde los once años.", 0, .05, 'definicion', 1),
    'estudioso': ("Estudioso", "Toma apuntes en la charla técnica. Con colores.", .018, 0, 'tactica', 0),
    'fiestero': ("Fiestero", "Los lunes entrena con gafas oscuras.", -.025, 0, 'descanso', 3),
    'egoista': ("No la suelta", "El último pase lo dio en la escuela primaria.", -.005, .05, 'definicion', 1),
    'guapo': ("Guapo", "Mete la pierna donde otros no meten ni la mano.", .008, .10, 'fisico', 1),
    'nervioso': ("Nervioso", "Antes de cada partido se amarra los guayos nueve veces.", -.010, -.15, 'descanso', 1),
    'obrero': ("Obrero", "Es el último en irse. Ya le dieron llaves.", .028, 0, 'fisico', 0),
    'celular': ("Pegado al celular", "Celebra los goles mirando si alguien grabó.", -.018, 0, 'tecnica', 2),
    'tragon': ("Buen diente", "El buffet le tiene más miedo que los defensas.", -.010, 0, 'fisico', 1),
    'zurda': ("Zurda bendita", "La derecha la usa para subirse al bus.", .010, .08, 'tecnica', 0),
}
# los que no van juntos
CHOCAN = (('perezoso', 'obrero'), ('callado', 'lider'), ('sangre_fria', 'nervioso'), ('estudioso', 'fiestero'),
          ('gimnasio', 'cristal'), ('tarde', 'obrero'))

ORIGENES = {
    'barrio': ("Del barrio", 50, (
        "Aprendió en una cancha con un poste de luz en el área chica.",
        "Jugaba por la gaseosa y nunca pagó una.",
        "Lo descubrieron el día que rompió el vidrio de la panadería desde media calle.",
        "En su cuadra ponían dos piedras de arco y a él de penúltimo. Ya no.",
        "Le decían «el alcalde»: pasaba por todas las calles sin pedir permiso.",
        "Empezó con un balón remendado y tres perros de defensa central.")),
    'colegio': ("Del colegio", 35, (
        "Goleador del intercursos. Perdió química, pero con honor.",
        "El profesor de educación física lloró cuando se lo llevaron.",
        "Jugaba con uniforme de colegio y zapatos de vestir. Igual ganaba.",
        "Su equipo quedó campeón y el rector se tatuó el marcador.",
        "Lo sacaron de clase para jugar y nunca más volvió a sentarse.",
        "Hizo un gol olímpico en el recreo. Hay once testigos y una tía.")),
    'hijo': ("Hijo de exjugador", 15, (
        "Su papá jugó en segunda y lo cuenta como si hubiera sido el mundial.",
        "El apellido pesa: el papá todavía sale en un afiche de la peluquería.",
        "En su casa se cenaba con tablero táctico.",
        "El papá era defensa de los que saludaban al tobillo. Él salió más fino.",
        "Creció en un vestuario. Su primera palabra fue «offside».",
        "Su papá falló un penal famoso. En la casa no se habla del tema.")),
}

FOCOS = {   # clave: (nombre, qué trabaja, atributos que suben)
    'libre': ("Sin plan", "Entrena con todos, como siempre.", ()),
    'fisico': ("Físico", "Piernas, choque y aire para noventa minutos.", ('fisico',)),
    'tecnica': ("Técnica", "Control, pase y que la pelota no le tenga miedo.", ('tecnica',)),
    'tactica': ("Táctica", "Dónde pararse y cuándo no correr como gallina.", ('mental', 'defensa')),
    'definicion': ("Definición", "Arco, arco y más arco. Pobre arquero.", ('ataque',)),
    'puesto': ("Otro puesto", "Aprende a jugar en un puesto vecino.", ('tecnica', 'mental')),
    'descanso': ("Descanso", "Dormir, comer y ver el mar. Recupera el ánimo.", ()),
}

ZONAS = {   # clave: (nombre, qué se espera, fracción de los ingresos anuales)
    'barrio': ("El barrio", "Barato y a la buena de Dios: puede salir un crack o un vendedor de seguros.", .0012),
    'region': ("La región", "Torneos escolares y ligas de pueblo. Menos sorpresas, para bien y para mal.", .0035),
    'extranjero': ("El extranjero", "Llegan más hechos, pero extrañan la comida y sale caro.", .0090),
}

# lo que dice el ojeador, de peor a mejor impresión
FRASES_PRUEBA = (
    ("Corre mucho. Hacia dónde, todavía no lo sabemos.", "Tiene unos guayos muy bonitos.",
     "Saludó a todos. Eso también suma."),
    ("Cumple. No enamora, pero cumple.", "Hizo todo bien y nada memorable.",
     "Si el fútbol fuera puntualidad, sería titular."),
    ("Tiene algo. No me pregunten qué.", "Dos controles que valieron el viaje.",
     "Se le nota que juega contento."),
    ("Ojo con este: lo marcaron tres y salió por el medio.", "Se me cayó la libreta con el segundo pase.",
     "Yo no lo dejaría subirse a otro bus."),
    ("Llamé a mi señora para contarle.", "Treinta años en esto y hoy volví a aplaudir.",
     "Si no lo fichamos nosotros, me lo llevo a mi casa."),
)

SUCESOS = {
    'oferta': {
        'titulo': "Preguntan por {c}", 'escena': 'telefono',
        'texto': "{rival} quiere llevarse a {n} y pone {monto} sobre la mesa. El presidente ya está contando los billetes con los ojos.",
        'opciones': (
            {'t': "Venderlo por {monto}", 'r': "{c} se despide de todos, hasta del perro. {rival} se lo lleva y la caja sonríe.", 'ef': (('vender',),)},
            {'t': "Pedir el doble", 'p': .35,
             'bien': ("{rival} traga saliva y paga. Nadie en la oficina sabe disimular la cara.", (('doble',), ('vender',))),
             'mal': ("{rival} cuelga. {c} sigue aquí y ya sabe cuánto vale.", (('animo', 4),))},
            {'t': "De aquí no sale", 'r': "{c} se entera de que dijiste que no y entrena como si le debiera plata a alguien.", 'ef': (('animo', 8),)})},
    'padres': {
        'titulo': "Los padres de {c} piden papeles", 'escena': 'oficina',
        'texto': "Llegaron el papá, la mamá y un tío «que sabe de leyes». Quieren contrato juvenil para {n}. El tío trajo su propio lapicero.",
        'opciones': (
            {'t': "Firmar el contrato", 'r': "Firmaron todos, incluido el tío donde no era. {c} queda atado al club.", 'ef': (('plata', -.0015), ('contrato',), ('animo', 10))},
            {'t': "Prometer que va a jugar", 'p': .6,
             'bien': ("Quedaron contentos. Ahora hay que cumplir.", (('animo', 6),)),
             'mal': ("El tío pidió la promesa por escrito. No la había. Silencio largo.", (('animo', -10),))},
            {'t': "Que esperen un año", 'r': "Se fueron sin tomarse el tinto. Mala señal.", 'ef': (('animo', -14),)})},
    'deja': {
        'titulo': "{c} quiere dejar el fútbol", 'escena': 'solo',
        'texto': "{n} entregó la ropa doblada. Dice que su primo le ofrece media empanadería y que allá nadie le grita «¡volvé, volvé!».",
        'opciones': (
            {'t': "Sentarse a hablar con él", 'p': .72,
             'bien': ("Hablaron dos horas, una de ellas de empanadas. Se queda.", (('animo', 26), ('saber', .1))),
             'mal': ("Te escuchó con respeto y se fue con más respeto todavía.", (('se_va',),))},
            {'t': "Darle dos semanas libres", 'r': "Volvió con harina en las orejas y ganas de jugar.", 'ef': (('animo', 18), ('crece', -.2))},
            {'t': "Desearle suerte", 'r': "Se va en paz. Te debe una docena de empanadas.", 'ef': (('se_va',),)})},
    'estalla': {
        'titulo': "{c} está imparable", 'escena': 'estrella',
        'texto': "{n} lleva semanas jugando a otra velocidad. En la tribuna de los juveniles ya hay más celulares que abuelos.",
        'opciones': (
            {'t': "Que entrene con los grandes", 'p': .6,
             'bien': ("Aguantó el ritmo y le pidió la camiseta al capitán. Creció en una semana.", (('crece', .8), ('saber', .15))),
             'mal': ("Los grandes no le pasaron una. Volvió callado.", (('animo', -14), ('saber', .1)))},
            {'t': "Presentarlo a la prensa", 'r': "Dio una entrevista de cuatro palabras y fue tendencia. Está feliz, y ya lo miran otros clubes.", 'ef': (('animo', 14), ('saber', .1))},
            {'t': "Esconderlo debajo de la mesa", 'r': "Sin cámaras, sin ruido. Trabaja tranquilo.", 'ef': (('crece', .4),)})},
    'tarde': {
        'titulo': "{c} llegó tarde. Otra vez", 'escena': 'entreno',
        'texto': "{n} apareció a mitad de la práctica con una arepa en la mano. Dice que el bus se varó. Vive a dos cuadras.",
        'opciones': (
            {'t': "Diez vueltas a la cancha", 'r': "Las dio. En la séptima pidió perdón; en la novena, agua.", 'ef': (('animo', -5), ('crece', .3))},
            {'t': "Hablar con él", 'p': .55,
             'bien': ("Compró un despertador. Lo trajo para mostrarlo.", (('animo', 8), ('crece', .3))),
             'mal': ("Prometió cambiar. A la semana llegó tarde a decir que no había cambiado.", (('crece', -.2),))},
            {'t': "Hacerse el que no vio", 'r': "Él contento. Los demás tomaron nota.", 'ef': (('animo', 5), ('todos', -3))})},
    'pelea': {
        'titulo': "{c} y {d} no se hablan", 'escena': 'pelea',
        'texto': "Todo empezó por un pase que no fue y siguió por un champú que tampoco era suyo. El vestuario juvenil está partido en dos.",
        'opciones': (
            {'t': "Ponerlos de pareja en todo", 'p': .6,
             'bien': ("Una semana cargando conos juntos y ya se cubren las bandas.", (('animo', 10), ('otro', 10), ('todos', 3))),
             'mal': ("Ahora discuten también en los calentamientos.", (('animo', -8), ('otro', -8)))},
            {'t': "Darle la razón a {c}", 'r': "{c} camina más derecho. {d}, no tanto.", 'ef': (('animo', 10), ('otro', -12))},
            {'t': "Que lo arreglen ellos", 'r': "Lo arreglaron jugando a la moneda. Más o menos.", 'ef': (('animo', -3), ('otro', -3))})},
    'examen': {
        'titulo': "{c} perdió matemáticas", 'escena': 'oficina',
        'texto': "El colegio manda decir que {n} sumó fuera de lugar. Si no recupera la materia, los papás lo sacan de los entrenamientos.",
        'opciones': (
            {'t': "Ponerle profesor", 'r': "Pasó con lo justo y ahora calcula el ángulo de los centros.", 'ef': (('plata', -.0003), ('animo', 8), ('crece', .2))},
            {'t': "Que falte dos semanas y estudie", 'r': "Recuperó la materia. Las piernas, después.", 'ef': (('crece', -.2), ('animo', 4))},
            {'t': "El fútbol no necesita álgebra", 'p': .5,
             'bien': ("Pasó copiando. No preguntes a quién.", (('animo', 3),)),
             'mal': ("Los papás lo castigaron un mes sin balón.", (('animo', -12), ('crece', -.3)))})},
    'amor': {
        'titulo': "{c} anda enamorado", 'escena': 'solo',
        'texto': "{n} dedicó el último gol, el penúltimo y un saque de banda. Desde entonces mira la tribuna más que la pelota.",
        'opciones': (
            {'t': "Dejarlo ser feliz", 'p': .6,
             'bien': ("Juega como volando. El amor también presiona arriba.", (('animo', 16), ('crece', .2))),
             'mal': ("Terminaron un viernes. El sábado hizo un autogol con dedicatoria.", (('animo', -14),))},
            {'t': "Pedirle cabeza", 'r': "Dice que sí a todo y suspira. Algo entendió.", 'ef': (('crece', .15), ('animo', -4))},
            {'t': "Invitarla a los partidos", 'r': "Ahora ella corrige la táctica mejor que tú.", 'ef': (('animo', 9),)})},
    'viral': {
        'titulo': "El video de {c}", 'escena': 'entreno',
        'texto': "{n} subió un video haciendo caños al utilero. Dos millones de vistas. El utilero pide regalías.",
        'opciones': (
            {'t': "Borrarlo y a entrenar", 'r': "Lo borró. Hay otras ocho copias, pero lo borró.", 'ef': (('animo', -6), ('crece', .25))},
            {'t': "Que el club lo publique", 'r': "La tienda vendió tres camisetas del utilero. {c} está en las nubes.", 'ef': (('plata', .0004), ('animo', 10), ('crece', -.1))},
            {'t': "Que le pida perdón al utilero", 'r': "Se dieron la mano. El utilero le devolvió el caño.", 'ef': (('animo', 3), ('todos', 3))})},
    'estiron': {
        'titulo': "{c} pegó el estirón", 'escena': 'entreno',
        'texto': "{n} creció ocho centímetros en unas vacaciones. Se tropieza con las líneas de cal y el pantalón le quedó de baño.",
        'opciones': (
            {'t': "Trabajo de coordinación", 'r': "Tres semanas de conos y ya maneja las piernas nuevas.", 'ef': (('crece', .4), ('animo', -3))},
            {'t': "Aprovecharlo por arriba", 'p': .55,
             'bien': ("Gana todas de cabeza. También las del bombillo del vestuario.", (('crece', .6), ('animo', 6))),
             'mal': ("Le dolieron las rodillas y hubo que parar.", (('crece', -.3), ('animo', -5)))},
            {'t': "Paciencia, ya se acomoda", 'r': "Se acomodó solo. Estrenó pantalón.", 'ef': (('animo', 3),)})},
    'agente': {
        'titulo': "Un señor de gafas oscuras", 'escena': 'telefono',
        'texto': "Un representante ronda a {n}. Le prometió botas doradas, un carro y un programa de televisión. {c} tiene {edad} años.",
        'opciones': (
            {'t': "Hablar primero con la familia", 'p': .7,
             'bien': ("La abuela lo sacó de la casa con la escoba. Caso cerrado.", (('animo', 7),)),
             'mal': ("La familia ya había elegido el color del carro.", (('animo', -10),))},
            {'t': "Darle contrato juvenil", 'r': "El señor de gafas se fue a mirar otro potrero.", 'ef': (('plata', -.0020), ('contrato',), ('animo', 8))},
            {'t': "Ignorarlo", 'r': "El señor sigue en la reja. Saluda.", 'ef': (('animo', -5),)})},
    'guayos': {
        'titulo': "Los guayos de {c}", 'escena': 'entreno',
        'texto': "{n} juega con unos guayos que ya ven la cancha por dentro. Los pegó con cinta. La cinta también está rota.",
        'opciones': (
            {'t': "Comprarle unos nuevos", 'r': "Durmió con ellos puestos. La mamá mandó foto.", 'ef': (('plata', -.0001), ('animo', 16))},
            {'t': "Que un veterano le regale los suyos", 'r': "Le quedan dos tallas grandes y no se los quita ni para comer.", 'ef': (('animo', 11), ('mentor',))},
            {'t': "Los cracks juegan hasta descalzos", 'r': "Jugó descalzo. Tiene seis curitas y una opinión sobre ti.", 'ef': (('animo', -10), ('crece', .1))})},
    'nostalgia': {
        'titulo': "{c} extraña la casa", 'escena': 'solo',
        'texto': "{n} lleva tres noches durmiendo con el teléfono en la oreja. Dice que la sopa de aquí no sabe a nada y que el perro ya no lo reconoce.",
        'opciones': (
            {'t': "Traer a la mamá una semana", 'r': "La mamá cocinó para toda la casa juvenil. Nadie quiere que se vaya.", 'ef': (('plata', -.0002), ('animo', 18), ('todos', 4))},
            {'t': "Darle unos días en su casa", 'r': "Volvió con tres kilos más y otra cara.", 'ef': (('animo', 14), ('crece', -.15))},
            {'t': "Que se vaya acostumbrando", 'p': .4,
             'bien': ("Aprendió a hacer la sopa. Le queda horrible, pero es suya.", (('animo', 5), ('crece', .2))),
             'mal': ("Come poco y habla menos.", (('animo', -14),))})},
    'idolo': {
        'titulo': "{c} quiere conocer a {figura}", 'escena': 'idolo',
        'texto': "{n} tiene el cuarto empapelado con {figura}. Pregunta si puede verlo entrenar «sin molestar». Ya trajo marcador para el autógrafo.",
        'opciones': (
            {'t': "Que entrenen juntos un día", 'p': .75,
             'bien': ("{figura} le enseñó un truco y {c} no ha parado de repetirlo.", (('animo', 14), ('crece', .4))),
             'mal': ("Le tocó un mal día a {figura}: ni lo saludó. Se cayeron dos afiches.", (('animo', -10),))},
            {'t': "Un autógrafo y a correr", 'r': "Lo enmarcó. Firma algo torcida, pero firma.", 'ef': (('animo', 7),)},
            {'t': "Los ídolos se ganan", 'r': "Quitó un afiche y puso una foto suya. Va bien.", 'ef': (('crece', .25), ('animo', -4))})},
    'buffet': {
        'titulo': "El misterio de los catorce pasteles", 'escena': 'oficina',
        'texto': "Faltan catorce pasteles en la cocina de la casa juvenil. {n} tiene azúcar en las cejas y una coartada muy floja.",
        'opciones': (
            {'t': "Dieta y doble turno", 'r': "Bajó dos kilos y subió dos marchas.", 'ef': (('crece', .35), ('animo', -8))},
            {'t': "Que cocine él para todos", 'r': "Le quedaron mejores que los originales. El grupo lo ama.", 'ef': (('animo', 8), ('todos', 4))},
            {'t': "Pedir más pasteles", 'r': "Llegaron treinta. Duraron una noche.", 'ef': (('animo', 9), ('crece', -.25))})},
    'seleccion': {
        'titulo': "A {c} lo llama la selección juvenil", 'escena': 'estrella',
        'texto': "Dos semanas de concentración con los mejores de su edad. {n} ya empacó. Empacó mal: lleva cuatro medias y un trofeo del colegio.",
        'opciones': (
            {'t': "Que vaya y aprenda", 'p': .75,
             'bien': ("Jugó dos partidos y volvió hablando de «procesos». Volvió mejor.", (('crece', .6), ('saber', .2), ('animo', 10))),
             'mal': ("Lo tuvieron de recogebolas. Volvió cansado y con frío.", (('animo', -8), ('saber', .1)))},
            {'t': "Pedir que se quede", 'r': "Se quedó. Desempacó muy despacio, para que se notara.", 'ef': (('animo', -14), ('crece', .15))})},
    'banca': {
        'titulo': "{c} quiere jugar más", 'escena': 'banca',
        'texto': "{n} dice que conoce cada tabla de la banca por su nombre. La del medio se llama Rosalba. Pide minutos.",
        'opciones': (
            {'t': "Darle una oportunidad", 'p': .55,
             'bien': ("Entró y la rompió. Rosalba lo extraña.", (('animo', 14), ('crece', .4))),
             'mal': ("Le pesaron las piernas y las ganas.", (('animo', -5), ('crece', .1)))},
            {'t': "Que se lo gane entrenando", 'r': "Apretó los dientes y corrió. Algo de razón tenías.", 'ef': (('crece', .3), ('animo', -6))},
            {'t': "Decirle la verdad: falta", 'r': "Agradeció la franqueza. Después de una semana.", 'ef': (('saber', .15), ('animo', -4))})},
    'cano': {
        'titulo': "{c} le hizo un caño a {figura}", 'escena': 'idolo',
        'texto': "Pasó en la práctica conjunta, delante de todos. {figura} se quedó mirando el pasto un rato largo. El silencio se oyó en la ciudad.",
        'opciones': (
            {'t': "Aplaudir", 'r': "{c} sonríe hasta dormido. {figura} pidió revancha.", 'ef': (('animo', 13), ('crece', .15))},
            {'t': "Que le cargue los conos", 'r': "Los cargó. {figura} le enseñó a defenderse de los caños.", 'ef': (('crece', .4), ('animo', -4))},
            {'t': "Prohibir los caños un mes", 'r': "Aprendió a pasarla. También a poner mala cara.", 'ef': (('crece', .25), ('animo', -11))})},
    'beca': {
        'titulo': "Una beca para {c}", 'escena': 'oficina',
        'texto': "Una universidad le ofrece a {n} estudiar gratis y jugar los sábados. En la casa están divididos: papá balón, mamá diploma.",
        'opciones': (
            {'t': "Pagarle los estudios aquí", 'r': "Estudia de noche y entrena de día. No tiene tiempo ni de quejarse.", 'ef': (('plata', -.0006), ('contrato',), ('animo', 12))},
            {'t': "Convencerlo con fútbol", 'p': .6,
             'bien': ("Le mostraste el estadio lleno. Se queda.", (('animo', 8),)),
             'mal': ("El rector también tenía estadio. Se va a estudiar.", (('se_va',),))},
            {'t': "Que acepte la beca", 'r': "Será el ingeniero que mejor le pega de zurda.", 'ef': (('se_va',),)})},
    'hermano': {
        'titulo': "{c} trajo a su hermano", 'escena': 'entreno',
        'texto': "{n} dice que el hermano menor es mejor que él. El hermano no habla, pero trajo sus propios guayos y una mirada de asesino.",
        'opciones': (
            {'t': "Probarlo ya mismo", 'p': .4,
             'bien': ("¡Era verdad! El hermanito se queda en la cantera.", (('hermano',), ('animo', 12))),
             'mal': ("El hermano era mejor… comiendo empanadas. Pero gracias por mirar.", (('animo', 5),))},
            {'t': "Que vuelva el otro año", 'r': "Se llevó una camiseta firmada y anotó la fecha.", 'ef': (('animo', 2),)},
            {'t': "Uno por familia, gracias", 'r': "{c} entendió. El hermano no parpadeó en ningún momento.", 'ef': (('animo', -7),)})},
}

# por dónde anda el que se fue sin firmar con los grandes (sale el mismo siempre, y cambia con los años)
DESTINOS = (
    ("Puso una panadería. Los croissants tienen efecto.", "Ya tiene tres panaderías. Ninguna abre los sábados: hay partido."),
    ("Es goleador del torneo del barrio y cobra en gaseosas.", "Tres veces goleador del barrio. Ya cobra en almuerzos."),
    ("Maneja el bus que lo llevaba a entrenar. Ahora sí llega a tiempo.", "Le puso el escudo del club al bus. Sin permiso."),
    ("Juega en tercera, en una cancha con vista a unas vacas.", "Capitán en tercera. Las vacas ya lo reconocen."),
    ("Estudia fisioterapia. Dice que ahora entiende sus rodillas.", "Es fisioterapeuta. Tiene a medio torneo del barrio en la camilla."),
    ("Da clases de fútbol a niños de seis años. Pierde seguido.", "Una de sus alumnas ya le hace caños."),
    ("Comenta partidos por la radio de la cuadra.", "Pasó a la radio de la ciudad. Todavía grita los laterales."),
    ("Es árbitro. Dice que alguien tenía que hacerlo.", "Árbitro de primera B. No lo invitan a los asados."),
)

RELATO = {   # tipo de viñeta del partido juvenil: frases
    'salida': ("Salen al campo. {c} saluda a la tribuna: es la mamá.", "La tribuna está llena: catorce personas y un perro.",
               "{c} pisa el pasto con el pie derecho, vuelve y lo pisa otra vez."),
    'gol': ("¡Gol de {c}! El arquero todavía pregunta por dónde pasó.", "¡Gol! {c} la mandó donde duermen las arañas.",
            "¡La metió {c}! Celebra hacia la banca y se resbala. Vale igual."),
    'gol_otro': ("Gol de {rival}. Un rebote, una rodilla y mala suerte.", "Marca {rival}. Silencio de biblioteca.",
                 "{rival} hace el suyo y lo celebra como si fuera navidad."),
    'atajada': ("¡Vuela el arquero! La sacó con la uña y con la fe.", "¡Atajada! El balón ya estaba buscando la red.",),
    'ocasion': ("{c} se la jugó solo y el palo dijo que no.", "{c} dejó a dos sentados y remató a la luna."),
    'penales': ("Empate. Se define por penales y nadie en la banca mira.",),
    'gana': ("¡Final! Los pelados se abrazan en el pasto y {c} pierde un guayo.",),
    'campeon': ("¡Campeones! {c} levanta la copa y casi se le cae encima.",),
    'pierde': ("Se acabó. Los chicos se quedan sentados un rato. Mañana entrenan igual.",),
}
