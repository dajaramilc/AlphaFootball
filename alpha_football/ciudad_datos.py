# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ciudad deportiva: los datos (sin lógica).
Especialidades, parejas que se ayudan, rasgos y nombres de los encargados, y los sucesos con sus salidas.
Los efectos son los de ciudad.PASOS; el dinero de los sucesos va en fracción de los ingresos base del club.
"""
from __future__ import annotations

# --- especialidades: en el nivel 3 y en el 5 se elige una de las dos (la misma dos veces cuenta doble) ---
RAMAS = {
    'estadio': {'a': {'nombre': "Palcos con mantel", 'da': {'taquilla': .06}, 'dice': "+6% de taquilla"},
                'b': {'nombre': "Tribuna popular", 'da': {'empuje': .006}, 'dice': "+0,6% de empuje en casa"}},
    'entrenamiento': {'a': {'nombre': "Escuela de técnica", 'da': {'desarrollo': .04}, 'dice': "+4% de progreso"},
                      'b': {'nombre': "Pista de arena", 'da': {'recuperacion': .03}, 'dice': "+3% de energía al día"}},
    'academia': {'a': {'nombre': "Semillero de cracks", 'da': {'desarrollo_u21': .08},
                       'dice': "+8% de progreso a los menores de 21"},
                 'b': {'nombre': "Vitrina de talentos", 'da': {'patrocinio': .02}, 'dice': "+2% de patrocinios"}},
    'clinica': {'a': {'nombre': "Piscina de rehabilitación", 'da': {'lesion_dias': -.05}, 'dice': "−5% de días de baja"},
                'b': {'nombre': "Laboratorio de prevención", 'da': {'lesion_prob': -.05},
                      'dice': "−5% de riesgo de lesión"}},
    'gimnasio': {'a': {'nombre': "Sala de potencia", 'da': {'desarrollo': .03}, 'dice': "+3% de progreso"},
                 'b': {'nombre': "Cuarto de hielo", 'da': {'recuperacion': .04}, 'dice': "+4% de energía al día"}},
    'tienda': {'a': {'nombre': "Museo de leyendas", 'da': {'patrocinio': .025}, 'dice': "+2,5% de patrocinios"},
               'b': {'nombre': "Fábrica de camisetas", 'da': {'camisetas': .07}, 'dice': "+7% de camisetas"}},
    'ojeadores': {'a': {'nombre': "Ojo de halcón", 'da': {'ojo': .15}, 'dice': "+15% de ojo para los jóvenes"},
                  'b': {'nombre': "Espías del rival", 'da': {'rinde': .003}, 'dice': "+0,3% en todos los partidos"}},
    'residencia': {'a': {'nombre': "Comedor de la abuela", 'da': {'moral': 1}, 'dice': "+1 de moral por semana al bajoneado"},
                   'b': {'nombre': "Cuartos de siesta", 'da': {'recuperacion': .03}, 'dice': "+3% de energía al día"}},
    'analisis': {'a': {'nombre': "Pizarra gigante", 'da': {'rinde': .003}, 'dice': "+0,3% en todos los partidos"},
                 'b': {'nombre': "Ciencia de datos", 'da': {'lesion_prob': -.03}, 'dice': "−3% de riesgo de lesión"}},
    'plaza': {'a': {'nombre': "Feria de comidas", 'da': {'taquilla': .04}, 'dice': "+4% de taquilla"},
              'b': {'nombre': "Murga y tambores", 'da': {'empuje': .004}, 'dice': "+0,4% de empuje en casa"}},
}

# --- parejas: las dos en nivel 4 ---
NIVEL_PAREJA = 4
PAREJAS = (
    {'id': 'casa', 'a': 'academia', 'b': 'residencia', 'nombre': "Casa y colegio", 'da': {'desarrollo_u21': .06},
     'dice': "+6% de progreso a los menores de 21"},
    {'id': 'cuerpo', 'a': 'clinica', 'b': 'gimnasio', 'nombre': "Cuerpo sano", 'da': {'lesion_prob': -.04},
     'dice': "−4% de riesgo de lesión"},
    {'id': 'pizarra', 'a': 'entrenamiento', 'b': 'analisis', 'nombre': "Del video a la cancha", 'da': {'rinde': .003},
     'dice': "+0,3% en todos los partidos"},
    {'id': 'fiesta', 'a': 'estadio', 'b': 'plaza', 'nombre': "Domingo completo", 'da': {'taquilla': .05},
     'dice': "+5% de taquilla"},
    {'id': 'idolos', 'a': 'tienda', 'b': 'ojeadores', 'nombre': "Cazadores de ídolos", 'da': {'camisetas': .05},
     'dice': "+5% de camisetas"},
)

# --- encargados ---
BUENOS = {
    'experto': {'nombre': "Experto", 'dice': "Su instalación rinde casi medio nivel más.", 'nivel': .4},
    'rapido': {'nombre': "Acelerado", 'dice': "Sus obras duran 15% menos.", 'dias': .85},
    'ahorrador': {'nombre': "Tacaño", 'dice': "Sus obras cuestan 8% menos y mantener, 25% menos.",
                  'costo': .92, 'mant': .75},
    'ordenado': {'nombre': "Ordenado", 'dice': "Sus obras nunca se retrasan.", 'retraso': 0.0},
    'querido': {'nombre': "Querido", 'dice': "+1 de confianza al mes si la directiva duda.", 'da': {'confianza': 1}},
    'motivador': {'nombre': "Motivador", 'dice': "+1 de moral por semana al que anda bajoneado.", 'da': {'moral': 1}},
}
MALOS = {
    'gastador': {'nombre': "Botaratas", 'dice': "Mantener le sale 30% más caro.", 'mant': 1.3},
    'lento': {'nombre': "Sin afán", 'dice': "Sus obras duran 10% más.", 'dias': 1.1},
    'despistado': {'nombre': "Despistado", 'dice': "El doble de riesgo de retraso en obra.", 'retraso': 2.0},
    'caro': {'nombre': "Fino", 'dice': "Sus obras cuestan 5% más: todo importado.", 'costo': 1.05},
}
NOMBRES_ENCARGADO = ("Efraín", "Ovidio", "Rigoberto", "Aníbal", "Gildardo", "Hermes", "Plinio", "Nepomuceno", "Eulalio",
                     "Fabricio", "Casimiro", "Teófilo", "Bernabé", "Eustaquio", "Ladislao", "Práxedes", "Isidro", "Leovigildo")
APELLIDOS_ENCARGADO = ("Tornillo", "Ladrillo", "Barriga", "Escoba", "Candado", "Manguera", "Carretilla", "Bombillo",
                       "Serrucho", "Cemento", "Buñuelo", "Portón", "Cascabel", "Pantano", "Remiendo", "Chancleta",
                       "Zapata", "Bodega")

# --- sucesos ---
# (texto de la salida, efectos, lo que pasa). Efectos: dinero (fracción de la base), confianza, moral, dias (de la
# primera obra), adorno (algo que se queda a vivir en la ciudad). La última salida es la que corre si nadie responde.
SUCESOS = {
    'perro': {'titulo': "Un perro se mudó al césped", 'donde': 'entrenamiento',
              'texto': "Entrena más que varios. Corre las bandas, muerde los conos y se come los petos. Los jugadores ya le "
                       "pusieron nombre: Míster.",
              'salidas': (("Ficharlo de mascota", {'dinero': -.0006, 'moral': 2, 'adorno': 'perro'},
                           "Míster firmó con la pata. Contrato de por vida y salchichón los domingos."),
                          ("Buscarle familia", {'confianza': 1}, "Se fue a vivir con la señora de la taquilla. Visita los lunes."),
                          ("Hacerse el loco", {'moral': -1}, "El perro se fue solo, muy digno. El vestuario te mira raro."))},
    'gallinas': {'titulo': "Gallinas en el área chica", 'donde': 'estadio',
                 'texto': "El vecino asegura que el terreno era de su abuela y soltó doce gallinas en el estadio. Una ya puso "
                          "un huevo en el punto penal.",
                 'salidas': (("Comprarle las gallinas", {'dinero': -.0012, 'confianza': 1},
                              "Desayuno con huevo para todos hasta diciembre."),
                             ("Invitarlo a un palco", {'dinero': -.0006, 'moral': 1}, "Vino con toda la familia y una gallina."),
                             ("Que las espante el portero", {'moral': -1}, "Tardó tres horas. No atajó ninguna."))},
    'grafiti': {'titulo': "Amaneció un mural en la pared", 'donde': 'plaza',
                'texto': "Alguien pintó de noche a tu capitán con alas y corona. Está mal de nariz, pero la gente hace fila "
                         "para la foto.",
                'salidas': (("Contratar al artista", {'dinero': -.0010, 'confianza': 2, 'adorno': 'mural'},
                             "Ahora el mural tiene firma, luces y la nariz corregida."),
                            ("Dejarlo como está", {'moral': 1}, "El capitán pasa por ahí seis veces al día, «de casualidad»."),
                            ("Pintar la pared de blanco", {'dinero': -.0003, 'confianza': -1},
                             "A la mañana siguiente había otro, más grande y con bigote."))},
    'goteras': {'titulo': "Goteras en la residencia", 'donde': 'residencia',
                'texto': "Llueve más adentro que afuera. El lateral duerme con casco de buzo y el arquero dice que le sirve "
                         "para practicar.",
                'salidas': (("Cambiar el techo ya", {'dinero': -.0022, 'moral': 2}, "Techo nuevo. El buzo se quedó sin trabajo."),
                            ("Repartir baldes con el escudo", {'dinero': -.0004, 'confianza': 1},
                             "Los baldes se agotaron en la tienda. Nadie sabe por qué."),
                            ("Esperar a que escampe", {'moral': -2}, "Escampó el jueves. Siete resfriados."))},
    'alcalde': {'titulo': "El alcalde quiere su nombre", 'donde': 'estadio',
                'texto': "Ofrece pagar la pintura si el estadio lleva su nombre «solo un tiempito, unos cuarenta años».",
                'salidas': (("Ponerle su nombre a un baño", {'confianza': 2}, "Lo inauguró con discurso. Hubo fila."),
                            ("Aceptar la plata", {'dinero': .0022, 'confianza': -3}, "La hinchada tapó el letrero con una sábana."),
                            ("Decirle que lo piensas", {}, "Sigue esperando. Ya mandó hacer el busto."))},
    'hornos': {'titulo': "La cocinera pide horno nuevo", 'donde': 'residencia',
               'texto': "El de ahora solo tiene dos posiciones: crudo y carbón. Doña Berta amenaza con pasarse al rival, y el "
                        "rival ya le compró delantal.",
               'salidas': (("Horno industrial", {'dinero': -.0016, 'moral': 3}, "Hay pan de yuca a toda hora. El equipo es feliz."),
                           ("Un horno de segunda", {'dinero': -.0006, 'moral': 1}, "Tiene tres posiciones: crudo, carbón y sorpresa."),
                           ("Pedir domicilios", {'moral': -1}, "Van nueve pizzas con piña. Hay dos bandos en el vestuario."))},
    'balones': {'titulo': "El techo se tragó los balones", 'donde': 'gimnasio',
                'texto': "Hay 143 balones en el techo del gimnasio. El utilero no quiere subir porque, dice, allá arriba hay "
                         "«alguien ordenándolos».",
                'salidas': (("Llamar a los bomberos", {'dinero': -.0004, 'moral': 1}, "Bajaron 143 balones, dos guayos y un dron."),
                            ("Rifa para los niños del barrio", {'confianza': 2}, "El barrio entero en el techo. Fue precioso e ilegal."),
                            ("Comprar balones nuevos", {'dinero': -.0010}, "Ya van cuatro arriba."))},
    'fantasma': {'titulo': "Espantan en la clínica", 'donde': 'clinica',
                 'texto': "Las luces se prenden solas y alguien le vendó el tobillo sano al volante. El médico culpa al turno "
                          "de la noche; el turno de la noche, a un tal don Ulises, muerto en 1954.",
                 'salidas': (("Hacer visitas guiadas", {'dinero': .0010, 'moral': -1}, "Función a las ocho. Don Ulises no falla."),
                             ("Traer un electricista", {'dinero': -.0006, 'moral': 1}, "Era un cable. El tobillo sigue sin explicación."),
                             ("Dejarle un café servido", {}, "Amaneció vacío. Mejor no preguntar."))},
    'pelicula': {'titulo': "Quieren filmar una película", 'donde': 'estadio',
                 'texto': "Un director jura que será «la mejor película de fútbol de zombis de la historia». Necesita el estadio "
                          "tres noches y a tu central, sin maquillaje.",
                 'salidas': (("Alquilarlo", {'dinero': .0020, 'moral': -1}, "Encontraron sangre falsa hasta en el banquillo."),
                             ("Solo si sale el escudo", {'dinero': .0008, 'confianza': 1}, "El escudo sale dos segundos. Lo muerden."),
                             ("No, gracias", {}, "La filmaron en el estadio del rival. Nadie notó el maquillaje."))},
    'huerta': {'titulo': "Los pelados sembraron una huerta", 'donde': 'academia',
               'texto': "Tomates, cilantro y una calabaza que ya es más grande que el suplente del lateral. Está justo donde iba "
                        "el parqueadero.",
               'salidas': (("Dejarla y darles regadera", {'dinero': -.0004, 'moral': 2, 'adorno': 'huerta'},
                            "La calabaza tiene nombre, dorsal y cláusula."),
                           ("Venderla en la plaza", {'dinero': .0006, 'moral': -1}, "Se vendió todo menos el cilantro. Nunca se vende."),
                           ("Mover la huerta al techo", {'dinero': -.0003, 'confianza': 1}, "Ensalada con vista a la cancha."))},
    'estatua': {'titulo': "Una estatua que no se parece", 'donde': 'tienda',
                'texto': "La hinchada donó una estatua del goleador histórico. Quedó igualita… a un caballo. La familia del "
                         "goleador pide explicaciones; la del caballo, regalías.",
                'salidas': (("Ponerla en la entrada", {'confianza': 1, 'adorno': 'estatua'}, "Ya es el lugar más fotografiado del país."),
                            ("Mandar a corregirla", {'dinero': -.0012, 'moral': 1}, "Ahora parece un caballo contento."),
                            ("Guardarla en la bodega", {'confianza': -1}, "De noche, el vigilante la saluda por si acaso."))},
    'dron': {'titulo': "Un dron sobre el entrenamiento", 'donde': 'analisis',
             'texto': "Zumba, graba y tiene una calcomanía del rival mal despegada. El utilero ya sacó la cauchera.",
             'salidas': (("Entrenar jugadas falsas", {'confianza': 2}, "El rival preparó media semana un córner con pirámide humana."),
                         ("Bajarlo de un balonazo", {'moral': 2, 'dinero': -.0004}, "Lo bajó el arquero suplente. Es su único mano a mano."),
                         ("Saludar a la cámara", {}, "El video tiene dos millones de vistas."))},
    'vendedor': {'titulo': "Guerra de las empanadas", 'donde': 'plaza',
                 'texto': "Doña Gladys y don Saúl se disputan la misma esquina. Ella dice que él copia el ají. Él dice que el ají "
                          "es patrimonio de la humanidad.",
                 'salidas': (("Concurso con jurado", {'moral': 2, 'dinero': -.0003}, "Ganó el jurado: quince empanadas por cabeza."),
                             ("Cobrarles puesto a los dos", {'dinero': .0010, 'confianza': -1}, "Se aliaron contra ti. Ahora valen el doble."),
                             ("No meterse", {'confianza': -1}, "Volaron empanadas. Una pegó en el escudo."))},
    'maquina': {'titulo': "La excavadora encontró algo", 'donde': 'entrenamiento', 'pide': 'obra',
                'texto': "Huesos enormes. El capataz dice que es un dinosaurio; el utilero, que es el asado de 1987.",
                'salidas': (("Llamar al museo", {'dias': 6, 'confianza': 2, 'dinero': .0008}, "¡Dinosaurio! Zurdo, por la cadera."),
                            ("Seguir cavando", {'dias': -3, 'confianza': -1}, "La obra vuela. El asado de 1987 no se discute más."),
                            ("Taparlo con cuidado", {}, "Quedó de amuleto debajo del punto penal."))},
    'obreros': {'titulo': "Los obreros piden partido", 'donde': 'entrenamiento', 'pide': 'obra',
                'texto': "Retan a los suplentes: si ganan, viernes libre; si pierden, trabajan el sábado. El de la mezcladora "
                         "patea durísimo.",
                'salidas': (("Que se juegue", {'dias': -4, 'moral': 1}, "Ganaron los suplentes por uno. Trabajo el sábado, con orgullo."),
                            ("Partido y asado", {'dinero': -.0006, 'moral': 3}, "Empate, costilla y abrazos. Nadie trabajó, nadie se quejó."),
                            ("A trabajar", {'moral': -1}, "Trabajan en silencio. Un silencio muy lento."))},
    'abuela': {'titulo': "Doña Rosalba vive en la grada", 'donde': 'estadio',
               'texto': "Hincha desde 1949. Descubrieron que nunca se va: tiene cobija, radio y matera en la fila 12. Dice que "
                        "así no pierde el puesto.",
               'salidas': (("Darle abono vitalicio", {'dinero': -.0004, 'confianza': 2}, "Ya entra por la puerta. A veces."),
                           ("Nombrarla madrina", {'moral': 2}, "Regaña al árbitro por el altavoz. Está prohibido y es buenísimo."),
                           ("Pedirle que se vaya", {'confianza': -2}, "Se fue a la fila 13."))},
    'influencer': {'titulo': "Un famoso quiere entrenar", 'donde': 'gimnasio',
                   'texto': "Tiene nueve millones de seguidores y cero dominio de balón. Ofrece «visibilidad», que no sirve para "
                            "pagar la luz.",
                   'salidas': (("Cobrarle la clase", {'dinero': .0012, 'moral': -1}, "Pidió repetir el video del gol. Dieciséis veces."),
                               ("Que entrene con los pelados", {'moral': 2}, "Le hicieron siete túneles. Los subió todos."),
                               ("Decirle que no hay cupo", {}, "Grabó un video llorando en la portería."))},
    'apagon': {'titulo': "Se fue la luz en todo el barrio", 'donde': 'plaza',
               'texto': "Media ciudad a oscuras y el único generador es el tuyo. Los vecinos llegan con neveras, celulares y una "
                        "pecera.",
               'salidas': (("Abrirles las puertas", {'dinero': -.0008, 'confianza': 3}, "Noche de película en la cancha. La pecera está bien."),
                           ("Prestar el generador a la clínica del barrio", {'dinero': -.0004, 'confianza': 2},
                            "Nació un niño. Se llama como el portero suplente."),
                           ("Apagar y a dormir", {'confianza': -1}, "Alguien gritó «¡préndanla!» hasta las cuatro."))},
    'cabras': {'titulo': "Cabras para cortar el césped", 'donde': 'entrenamiento',
               'texto': "El jardinero propone cambiar la podadora por diez cabras: «ecológico, barato y con abono incluido».",
               'salidas': (("Aprobado", {'dinero': .0006, 'moral': 1}, "El césped, perfecto. Se comieron dos banderines y un contrato."),
                           ("Una cabra, de prueba", {'moral': 1}, "Se llama Diez. Ocupa el espacio entre líneas."),
                           ("Comprar podadora", {'dinero': -.0008}, "Hace más ruido que las cabras y no da leche."))},
    'cartas': {'titulo': "Un niño mandó los planos", 'donde': 'academia',
               'texto': "Trae dibujado un estadio con tobogán, foso de cocodrilos y vestuario de chocolate. Adjunta "
                        "presupuesto: cuarenta pesos.",
               'salidas': (("Invitarlo un día al club", {'confianza': 2, 'dinero': -.0002}, "Pidió hablar con el arquitecto. Lo regañó."),
                           ("Colgar los planos en la oficina", {'moral': 1}, "El presidente pregunta por el foso cada lunes."),
                           ("Responderle con cariño", {}, "Contestó: «entiendo, pero el tobogán no se negocia»."))},
}
