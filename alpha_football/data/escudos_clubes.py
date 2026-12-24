# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Escudo de cada club, pensado para que recuerde al real sin copiarlo.

ESCUDOS: nombre del juego -> (silueta, división, motivo[, detalles]). Los nombres de silueta, división y motivo son
los de ui/escudos.py; 'iniciales' pone las de la parodia. Detalles, separados por espacios: corona, estrellasN,
aureola, borde (filete del segundo color), disco (el motivo en un círculo blanco) e inv (colores al revés).
El comentario dice qué mirar del escudo real. Los colores salen de identidad.py.

SIN_LETRAS: el símbolo de los que solo llevan iniciales, para cuando el escudo va sin letras (el partido y las
láminas). Los que no están ahí ya se reconocen por sus rayas, su banda o sus estrellas.
"""

ESCUDOS = {
    # ── Inglaterra
    'Manchester Billete': ('anillo', 'liso', 'barco'),                       # redondo con el barco
    'Arsenal Pechofrio': ('moderno', 'liso', 'canon'),                       # el cañón
    'Pool de Higado': ('frances', 'liso', 'ave', 'borde'),                   # el pájaro del puerto
    'Manchester Desunido': ('clasico', 'jefe', 'demonio'),                   # el diablo
    'Chelsea Guarderia': ('anillo', 'liso', 'leon'),                         # león dentro del anillo
    'Spurs sin Copas': ('ovalo', 'liso', 'gallo'),                           # gallo sobre el balón
    'Newcastle Petrodolar': ('suizo', 'bastones', 'castillo', 'corona'),     # rayas y castillo
    'Aston Villano': ('clasico', 'liso', 'leon', 'estrellas1'),              # león y estrella europea
    'Nottingham Deforestado': ('cuadrado', 'liso', 'arbol', 'estrellas2'),   # el árbol y dos estrellas
    'Brighton Algoritmo': ('anillo', 'liso', 'ave'),                         # la gaviota
    'Crystal Palacete': ('clasico', 'bastones', 'aguila'),                   # águila sobre rayas
    'Everton Caramelo': ('suizo', 'liso', 'torre', 'borde'),                 # la torre
    'Burnley Express': ('clasico', 'jefe', 'leon', 'corona'),
    'Sheffield United-Aires': ('anillo', 'bastones', 'espadas'),             # las dos espadas
    'Luton Towner': ('suizo', 'franja', 'abeja'),
    'Leeds Champion': ('cuadrado', 'jefe', 'rosa'),                          # la rosa
    'Sunderland Til-I-Get-Back': ('clasico', 'cuartos', 'leon', 'corona'),
    'Middlesbrough-ugh': ('redondo', 'liso', 'leon', 'borde'),
    'Leicester Milagrito': ('anillo', 'liso', 'zorro'),
    'Ipswich Tractorista': ('suizo', 'jefe', 'caballo'),
    'Southampton Santitos': ('clasico', 'bastones', 'balon', 'aureola'),     # la aureola
    'Norwich Canarito': ('frances', 'liso', 'ave'),                          # el canario
    'West Bromista': ('frances', 'bastones', 'ave'),                         # el tordo sobre rayas
    'Wrexham Hollywood': ('moderno', 'mitades', 'dragon'),

    # ── España
    'Real Madriz': ('redondo', 'banda', 'iniciales', 'corona'),              # círculo, banda y corona
    'FC Farcelona': ('moderno', 'bastones', 'balon'),                        # la olla con rayas y balón
    'Patetico de Madriz': ('triangulo', 'bastones', 'oso'),                  # el oso sobre rayas
    'Girona Sorpresa': ('rombo', 'bastones', 'iniciales'),
    'Real Suciedad': ('redondo', 'bastones', 'bandera', 'corona'),
    'Athletic de Bilbao': ('clasico', 'bastones', 'puente'),                 # el puente
    'Submarino Oxidado': ('suizo', 'bastones', 'iniciales', 'corona'),
    'Betis Manque Pierda': ('triangulo', 'bastones', 'iniciales', 'corona'),
    'Sevilla Sin Monchi': ('clasico', 'jefe', 'balon', 'borde'),
    'Valencia Sin Estadio': ('suizo', 'aros', 'murcielago'),                 # el murciélago
    'Celta de Viejo': ('frances', 'liso', 'cruz', 'corona'),                 # la cruz
    'Rayo Vallecansado': ('clasico', 'banda', 'rayo'),
    'Real Racing Acelerado': ('redondo', 'liso', 'iniciales', 'corona borde'),
    'Depor Tivo': ('redondo', 'banda', 'balon', 'corona'),
    'UD Almeríaso': ('cuadrado', 'bastones', 'castillo', 'corona'),
    'Las Palma-Hand': ('suizo', 'mitades', 'palmera', 'corona'),
    'Graná CF': ('clasico', 'aros', 'iniciales', 'corona'),                  # aros horizontales
    'Eibar Plus': ('frances', 'bastones', 'torre'),
    'Malaga Boqueron': ('gota', 'bastones', 'ancla', 'corona'),
    'Sporting Fabada': ('clasico', 'bastones', 'iniciales', 'corona'),
    'Real Zaragozo Maño': ('suizo', 'cuartos', 'leon', 'corona'),
    'Valladolid Sin Fenomeno': ('frances', 'bastones', 'castillo', 'corona'),
    'Leganes Pepinero': ('redondo', 'bastones', 'iniciales', 'borde'),
    'Cadiz Chirigota': ('ojival', 'bastones', 'leon', 'corona'),

    # ── Italia
    'Piamonte Calcio': ('ovalo', 'bastones', 'iniciales'),                   # óvalo blanquinegro
    'Inter de Milan Roto': ('anillo', 'liso', 'iniciales'),                  # monograma en anillos
    'Milan Abuelo': ('ovalo', 'bastones', 'cruz'),                           # rayas y cruz
    'Napoli Pizzeria': ('redondo', 'liso', 'iniciales', 'borde'),            # la N en su círculo
    'Roma Imperio Caido': ('frances', 'corte', 'lobo'),                      # la loba
    'Lazio Aguila Calva': ('suizo', 'liso', 'aguila'),
    'Atalanta Diosa Cansada': ('redondo', 'mitades', 'casco'),               # la cabeza de la diosa
    'Fiorentina Violeta Marchita': ('rombo', 'liso', 'lirio'),               # rombo con lirio
    'Bologna Mortadela': ('ovalo', 'cuartos', 'iniciales'),
    'Como Lago Rico': ('redondo', 'liso', 'montana', 'corona'),
    'Torino Granate Triste': ('clasico', 'liso', 'toro'),
    'Genoa Pesto': ('clasico', 'mitades', 'dragon'),                         # el grifo
    'Sampdoria Sin Mancini': ('suizo', 'franja', 'ancla'),                   # franjas y marinero
    'Palermo Cannolo': ('ojival', 'mitades', 'aguila'),
    'Bari Focaccia': ('redondo', 'banda', 'gallo'),                          # el gallito
    'Spezia Picante': ('clasico', 'bastones', 'aguila'),
    'Venezia Inundada': ('frances', 'liso', 'leon', 'borde'),                # el león alado
    'Empoli Empolvado': ('anillo', 'liso', 'estrella'),
    'Monza Pit Stop': ('ojival', 'franja', 'espadas', 'corona'),
    'Modena Balsamico': ('redondo', 'cuartos', 'ave'),                       # el canario
    'Frosinone Congelado': ('suizo', 'liso', 'leon'),
    'Catanzaro Lejano': ('frances', 'mitades', 'aguila'),
    'Cesena Cenita': ('redondo', 'liso', 'caballo'),                         # el caballito de mar
    'Padova Doctorado': ('cuadrado', 'cruz', 'ninguno'),                     # la cruz de la ciudad

    # ── Brasil
    'Flamenguito': ('suizo', 'aros', 'iniciales'),
    'Palmerinha': ('anillo', 'liso', 'iniciales'),
    'Botaagua': ('ojival', 'liso', 'estrella'),                              # la estrella solitaria
    'Don Pablo': ('triangulo', 'jefe', 'iniciales', 'borde'),                # escudo en punta con jefe
    'Flumando': ('suizo', 'banda', 'iniciales'),
    'Gremiont': ('redondo', 'bastones', 'iniciales', 'estrellas3'),
    'Corinchados': ('anillo', 'liso', 'ancla'),                              # anillo con ancla y remos
    'Colorado Desteñido': ('redondo', 'liso', 'iniciales', 'borde'),
    'Galo Cansado': ('clasico', 'bastones', 'gallo', 'estrellas1'),
    'Cruzeiro Endeudado': ('redondo', 'liso', 'cruzsur', 'borde'),           # la Cruz del Sur
    'Bahía Citizen': ('anillo', 'franja', 'bandera'),
    'Vasco da Goma': ('suizo', 'banda', 'cruz'),                             # banda y cruz de Malta
    'Palmeiras de Sao Paulo B': ('anillo', 'liso', 'iniciales', 'inv'),
    'Santos Dumont B': ('frances', 'bastones', 'balon'),
    'Cruzeiro do Sul B': ('redondo', 'liso', 'cruzsur', 'inv'),
    'Corithians-SP B': ('anillo', 'liso', 'ancla', 'inv'),
    'Atletico Minera B': ('clasico', 'bastones', 'gallo', 'inv'),
    'Vasco da Gama B': ('suizo', 'banda', 'cruz', 'inv'),
    'Furacão Paranaense Apagado': ('cuadrado', 'banda', 'rayo'),             # el huracán
    'Coxa Branca Flaca': ('anillo', 'aros', 'iniciales'),
    'Goiás Esmeralda Falsa': ('suizo', 'liso', 'ave', 'borde'),
    'Tigre Carbonizado de Criciúma': ('clasico', 'franja', 'tigre'),
    'Coelho Mineiro Cansado': ('frances', 'mitades', 'conejo'),
    'Chapecoense Verdinha': ('gota', 'franja', 'balon', 'estrellas1'),

    # ── Argentina
    'Boca Grande': ('suizo', 'franja', 'iniciales', 'estrellas3'),           # franja y estrellas
    'River Au': ('clasico', 'banda', 'iniciales'),                           # la banda cruzada
    'Corriendo': ('frances', 'bastones', 'iniciales'),
    'Desindependiente': ('clasico', 'jefe', 'demonio'),                      # los diablos
    'San Lorenzont': ('ojival', 'bastones', 'iniciales'),
    'Talleres de tallarines': ('redondo', 'bastones', 'iniciales'),
    'Pincharratas de La Plata': ('gota', 'bastones', 'iniciales'),
    'Vélez Sarsfall': ('clasico', 'uve', 'iniciales'),                       # la V
    'Rosario Canalla': ('clasico', 'bastones', 'iniciales', 'estrellas2'),
    'Lanús Granate Oxidado': ('redondo', 'liso', 'iniciales', 'borde estrellas1'),
    'Argentinos Juniorsitos': ('redondo', 'banda', 'iniciales'),
    'Huracán Brisa': ('anillo', 'liso', 'globo'),                            # el globo
    'San Lorenzo de Boedo B': ('ojival', 'bastones', 'cruz', 'inv'),
    'Velez Sarfield Junior': ('clasico', 'uve', 'balon', 'inv'),
    'Estudiantes de la Plata B': ('gota', 'bastones', 'leon', 'inv'),
    'Newells Old Boys B': ('clasico', 'mitades', 'iniciales'),
    'Tigre de Victoria B': ('suizo', 'franja', 'tigre'),
    'Belgrano de Cordillera': ('frances', 'jefe', 'montana'),
    'Colón Sabalero Hundido': ('suizo', 'mitades', 'iniciales'),
    'Quilmes Cervecero': ('redondo', 'liso', 'iniciales', 'borde'),
    'Chacarita Funebrera': ('clasico', 'bastones', 'calavera'),
    'Santo Tucumano Pecador': ('ojival', 'bastones', 'iniciales', 'corona'),
    'Ferro Carril Oxidado': ('hexagono', 'liso', 'tren'),                    # el ferrocarril
    'Atlanta Bohemio Sin Plata': ('suizo', 'bastones', 'iniciales'),

    # ── Colombia
    'Narconal': ('suizo', 'bastones', 'iniciales', 'estrellas2'),
    'Pobres Vagos': ('anillo', 'liso', 'iniciales', 'estrellas2'),
    'ABerica de Cali': ('redondo', 'liso', 'demonio', 'borde'),              # el diablo
    'Junior daddy': ('gota', 'bastones', 'tiburon'),                         # los tiburones
    'Deportivo Casi': ('ovalo', 'liso', 'estrella', 'estrellas3'),
    'Independiente Chanda fe': ('clasico', 'mitades', 'leon'),
    'Deportes Llorima': ('suizo', 'mitades', 'flecha'),                      # el pijao
    'Once Faldas': ('triangulo', 'franja', 'iniciales', 'estrellas1'),
    'Poderoso de la Montaña Rusa': ('suizo', 'jefe', 'montana'),
    'Leopardos Desmanchados': ('clasico', 'bastones', 'tigre'),
    'Matecaña Averiada': ('redondo', 'banda', 'lobo'),
    'Volcánico Apagado de Pasto': ('clasico', 'liso', 'volcan'),
    'Equidad Segundita': ('redondo', 'liso', 'arbol', 'borde'),
    'Real Cartagenero': ('clasico', 'bastones', 'castillo'),                 # las murallas
    'Chicó Filial Sub-23': ('cuadrado', 'ajedrez', 'iniciales'),
    'Fortaleza Sin Título': ('clasico', 'liso', 'torre', 'borde'),
    'Leones del Valle B': ('frances', 'franja', 'leon'),
    'Valledupar Junior B': ('ojival', 'franja', 'sol'),
    'Cúcuta Motilón Quebrado': ('suizo', 'mitades', 'balon'),
    'Quindío Cafetero Frío': ('frances', 'aros', 'cafe'),                    # el grano de café
    'Huila Opita Caliente': ('clasico', 'banda', 'sol'),
    'Patriotas Sin Patria': ('clasico', 'jefe', 'bandera'),
    'Real Santander Sin Real': ('rombo', 'liso', 'corona'),
    'Bogotá FC Trancón': ('redondo', 'cruz', 'aguila'),

    # ── Uruguay
    'Penarol Roto': ('suizo', 'bastones', 'iniciales', 'estrellas5'),
    'Nacionall de Montevideo': ('clasico', 'banda', 'iniciales', 'estrellas3'),
    'Defensor Esporting': ('clasico', 'liso', 'torre'),                      # el faro
    'Danubio Seco': ('clasico', 'banda', 'iniciales'),
    'Liverpul Uruguayo': ('suizo', 'bastones', 'ave'),
    'Wanderers Perdidos': ('frances', 'bastones', 'iniciales'),
    'Racing Sin Frenos': ('ojival', 'bastones', 'iniciales'),
    'Cerro Largo Larguisimo': ('cuadrado', 'mitades', 'montana'),
    'Boston Rivera': ('gota', 'banda', 'estrella'),
    'River Platita': ('triangulo', 'bastones', 'ancla'),
    'Cerro Bajo': ('suizo', 'aros', 'montana'),
    'Juventud de las Piedritas': ('frances', 'mitades', 'iniciales'),
    'Fenix Quemado': ('clasico', 'liso', 'llama'),                           # el fénix
    'Rampla Juniors Seniors': ('redondo', 'bastones', 'ancla'),
    'Deportivo Mal Donado': ('redondo', 'cuartos', 'palmera'),
    'Atenas Sin Olimpo': ('suizo', 'franja', 'casco'),                       # casco griego
    'Tacuarembomba': ('ovalo', 'liso', 'sol', 'borde'),
    'Uruguay Montevideo Chiquito': ('suizo', 'bastones', 'sol'),
    'Colon Irritable': ('clasico', 'mitades', 'iniciales'),
    'Rentistas Sin Renta': ('redondo', 'bastones', 'estrella'),
    'Sud America del Norte': ('suizo', 'franja', 'iniciales'),
    'Villa Espanola Portuguesa': ('redondo', 'banda', 'torre'),
    'Central Espanol Periferico': ('clasico', 'cuartos', 'castillo'),
    'Albion Abuelito': ('cuadrado', 'mitades', 'iniciales'),

    # ── Ecuador
    'Barcelona Falso de Guayaquil': ('moderno', 'cuartos', 'balon', 'estrellas1'),
    'Liga de Quito Rota': ('clasico', 'uve', 'iniciales', 'estrellas1'),
    'Emelec Sin Luz': ('redondo', 'franja', 'iniciales'),
    'Independiente del Valle de Lagrimas': ('suizo', 'mitades', 'iniciales'),
    'Aucas Ausentes': ('clasico', 'liso', 'flecha'),                         # el indio
    'El Nacional Importado': ('rombo', 'cuartos', 'estrella'),
    'Deportivo Cuenca Seca': ('anillo', 'liso', 'montana'),
    'Universidad Catolica Atea': ('suizo', 'cruz', 'iniciales'),
    'Orense Sin Oro': ('clasico', 'mitades', 'sol'),
    'Delfin Varado': ('redondo', 'liso', 'delfin', 'borde'),
    'Tecnico Universitario Repitente': ('triangulo', 'bastones', 'copa'),
    'Mushuc Ruina': ('gota', 'franja', 'montana'),
    'Cumbaya Bailongo': ('redondo', 'franja', 'sol'),
    'Imbabura Sin Hielo': ('suizo', 'liso', 'montana', 'borde'),
    'Chacaritas Chiquitas': ('clasico', 'bastones', 'balon'),
    'Gualaceo Paseo': ('redondo', 'aros', 'puente'),
    'Independiente Juniors Panales': ('suizo', 'mitades', 'balon', 'inv'),
    '9 de Octubre Feriado': ('clasico', 'jefe', 'estrella'),
    'Guayaquil City Village': ('redondo', 'banda', 'palmera'),
    'Vargas Torres Chuecas': ('frances', 'bastones', 'torre'),
    'San Antonio Sin Novia': ('clasico', 'cruz', 'balon'),
    'Buhos Desvelados ULVR': ('cuadrado', 'liso', 'buho', 'borde'),
    'Olmedo Con Miedo': ('suizo', 'franja', 'castillo'),
    'Macara Macarena': ('frances', 'aros', 'arbol'),

    # ── Alemania
    'Bayerna de Munich': ('anillo', 'ajedrez', 'ninguno', 'estrellas5'),     # anillo y rombos
    'Borussia Dormund': ('redondo', 'liso', 'iniciales', 'borde'),
    'Bayer Neverkusen': ('apaisado', 'liso', 'leon'),                        # los leones
    'Leipzig Te Da Alas': ('apaisado', 'mitades', 'toro'),                   # los toros
    'Stuttgarra': ('clasico', 'jefe', 'cornamenta'),                         # las astas
    'Salchicha de Frankfurt': ('anillo', 'liso', 'aguila'),
    'Mönchen-Trabalenguas': ('rombo', 'bastones', 'iniciales'),
    'Hamburguesa SV': ('cuadrado', 'liso', 'rombo'),                         # cuadro con rombo
    'Músicos de Bremen': ('rombo', 'liso', 'iniciales'),                     # el rombo
    'Colonia Perfume': ('clasico', 'liso', 'cabra', 'corona'),               # la cabra
    'Unión Sin Muro': ('suizo', 'franja', 'iniciales'),
    'Schalke Cero Puntos': ('anillo', 'liso', 'iniciales', 'inv'),
    'Lobos de Wolfsburgo': ('anillo', 'liso', 'lobo'),
    'Berlina Rellena': ('redondo', 'aros', 'bandera'),                       # la banderita
    'Sankt Pirata': ('anillo', 'liso', 'calavera'),
    'Hannover 69': ('cuadrado', 'liso', 'iniciales', 'borde'),
    'Kaiser Chucrut': ('anillo', 'liso', 'demonio'),
    'Nuremberguer': ('redondo', 'mitades', 'castillo'),
    'Bochumbia': ('anillo', 'aros', 'iniciales'),
    'Darmstadtica': ('anillo', 'liso', 'lirio'),                             # los lirios
    'Heidi-nheim': ('suizo', 'mitades', 'engranaje'),
    'Holstein Quién': ('frances', 'cuartos', 'hoja'),                        # la ortiga
    'Dinamo Dresdentista': ('gota', 'jefe', 'iniciales'),
    'Karlsruido': ('clasico', 'jefe', 'iniciales'),

    # ── Francia
    'Paris Saint-Gayman': ('anillo', 'liso', 'eiffel'),                      # la torre en el círculo
    'Olympique Marsellesa': ('redondo', 'liso', 'iniciales', 'estrellas1'),
    'Olympique Leonés': ('clasico', 'jefe', 'leon'),
    'Mónaco Casino': ('clasico', 'sesgo', 'iniciales', 'corona'),            # partido en diagonal
    'Lila': ('octogono', 'jefe', 'lirio'),
    'Lens de Contacto': ('suizo', 'mitades', 'leon'),
    'Los Renos': ('clasico', 'mitades', 'lirio'),                            # el armiño bretón
    'Nice Try': ('clasico', 'bastones', 'aguila', 'borde'),
    'Estrasbús': ('clasico', 'banda', 'ave'),                                # la cigüeña
    'Too Loose': ('frances', 'liso', 'cruz', 'disco'),                       # la cruz occitana
    'El Otro París': ('ojival', 'liso', 'eiffel'),
    'Brestido': ('clasico', 'liso', 'barco'),
    'San Esteban': ('clasico', 'liso', 'estrella', 'borde'),
    'Nantes y Después': ('clasico', 'bastones', 'barco'),
    'Champaña de Reims': ('suizo', 'jefe', 'corona'),
    'Metz de Vacaciones': ('clasico', 'liso', 'dragon'),                     # el dragón de la ciudad
    'Montepelado': ('redondo', 'mitades', 'iniciales'),
    'Estrella Reciclada': ('anillo', 'liso', 'estrella'),                    # la estrella roja
    'Guingampa': ('hexagono', 'bastones', 'iniciales'),
    'Nancy Muñeca': ('redondo', 'liso', 'hoja', 'borde'),                    # el cardo
    'So Show': ('suizo', 'franja', 'leon'),                                  # los cachorros
    'Mostaza de Dijon': ('gota', 'liso', 'buho'),                            # la lechuza
    'Clermont a Pie': ('suizo', 'banda', 'volcan'),
    'Dunkerque Sin Barcos': ('clasico', 'corte', 'barco'),

    # ── Arabia
    'Al-Hilo': ('redondo', 'liso', 'luna', 'borde'),                         # la media luna
    'Al-Siuuu': ('gota', 'mitades', 'sol'),
    'Al-Adrenalina': ('ovalo', 'bastones', 'tigre'),                         # los tigres
    'Al-Alhelí': ('clasico', 'liso', 'palmera', 'corona'),
    'Al-Casino': ('frances', 'mitades', 'torre'),
    'Al-Diario': ('hexagono', 'liso', 'castillo'),                           # la ciudad antigua
    'Al-Champú': ('anillo', 'uve', 'iniciales'),
    'Neón': ('cuadrado', 'banda', 'rayo'),
    'Al-Etiqueta': ('suizo', 'bastones', 'palmera'),
    'Al-Taburete': ('clasico', 'franja', 'sol'),
    'Al-Fatal': ('redondo', 'mitades', 'espadas'),
    'Al-Colegio': ('suizo', 'aros', 'barco'),                                # el velero

    # ── Estados Unidos y Canadá
    'Inter Mi Ami': ('anillo', 'liso', 'ave'),                               # las garzas
    'Galaxia Lejana': ('suizo', 'banda', 'estrella'),
    'Ángeles Caídos': ('hexagono', 'liso', 'iniciales', 'borde'),
    'Chicago en Llamas': ('redondo', 'cruz', 'llama'),
    'Atlanta Desunida': ('anillo', 'bastones', 'iniciales'),
    'Seattle Sin Dormir': ('ojival', 'liso', 'eiffel', 'borde'),             # la torre
    'Nueva York Cheesecake': ('anillo', 'liso', 'iniciales'),
    'Red Bull Sin Alas': ('apaisado', 'liso', 'toro'),
    'Orlando Mickey': ('gota', 'liso', 'leon', 'borde'),
    'Toronto Raptado': ('suizo', 'jefe', 'hoja'),                            # la hoja de arce
    'Vancouver Bajo Cero': ('clasico', 'corte', 'montana'),
    'Colón Perdido': ('redondo', 'ajedrez', 'iniciales'),

    # ── Banco internacional (clubes de copa)
    'Paris Saint-Germain Sin Champions': ('anillo', 'franja', 'eiffel'),
    'Lata Bull Leipzig': ('apaisado', 'mitades', 'toro'),
    'Olympique Bullabesa': ('redondo', 'liso', 'iniciales', 'estrellas1'),
    'AS Paraiso Fiscal': ('clasico', 'sesgo', 'iniciales', 'corona'),
    'Lille Frio': ('octogono', 'jefe', 'lirio'),
    'Benfica Maldito': ('redondo', 'mitades', 'aguila'),                     # águila sobre la rueda
    'Puerto FC': ('suizo', 'bastones', 'dragon'),                            # el dragón
    'Sporting Sin Gyokeres': ('clasico', 'aros', 'leon'),
    'Ajax de Amsterdamnada': ('redondo', 'liso', 'casco', 'borde'),          # el héroe griego
    'PSV Eindhofen': ('ovalo', 'bastones', 'iniciales'),
    'Feyenoord de Rottendam': ('redondo', 'mitades', 'iniciales'),
    'Club Brujas': ('anillo', 'bastones', 'corona'),
    'Celtic de Glasgow Lluvioso': ('anillo', 'aros', 'trebol'),              # el trébol
    'Galatasaray Kebab': ('redondo', 'mitades', 'leon', 'estrellas3'),
    'Lata Bull Salzburgo': ('apaisado', 'jefe', 'toro'),
    'Dinamo de Zagreb Ajedrez': ('clasico', 'ajedrez', 'iniciales'),
    'Shakhtar Donetsko': ('suizo', 'bastones', 'martillos'),                 # los picos
    'Colo Colo Roto': ('clasico', 'liso', 'casco'),                          # el cacique
    'Olimpia Abuelo': ('redondo', 'franja', 'iniciales', 'estrellas3'),
    'Universitario de la U': ('anillo', 'liso', 'iniciales', 'borde'),
    'Bolivar Sin Aire': ('suizo', 'liso', 'sol', 'borde'),
}

# cómo se llaman algunos en la base de fábrica o en fichas viejas -> nombre en ESCUDOS
ALIAS = {'Real Vadrid': 'Real Madriz', 'Gordona': 'Girona Sorpresa', 'Flaco de bilbao': 'Athletic de Bilbao',
         'Peñaroloso': 'Penarol Roto', 'Boca Amargo': 'Boca Grande', 'Palmeirras': 'Palmerinha'}

SIN_LETRAS = {
    'Real Racing Acelerado': 'rayo', 'Bologna Mortadela': 'torre', 'Inter de Milan Roto': 'dragon', 'Napoli Pizzeria': 'volcan',
    'Palmerinha': 'palmera', 'Palmeiras de Sao Paulo B': 'hoja', 'Colorado Desteñido': 'estrella',
    'Lanús Granate Oxidado': 'castillo', 'Quilmes Cervecero': 'copa', 'Colón Sabalero Hundido': 'tiburon',
    'Pobres Vagos': 'corona', 'Juventud de las Piedritas': 'montana', 'Colon Irritable': 'barco', 'Albion Abuelito': 'leon',
    'Emelec Sin Luz': 'rayo', 'Independiente del Valle de Lagrimas': 'montana',
    'Borussia Dormund': 'abeja', 'Músicos de Bremen': 'gallo', 'Schalke Cero Puntos': 'martillos', 'Hannover 69': 'caballo',
    'Dinamo Dresdentista': 'engranaje', 'Karlsruido': 'castillo',
    'Olympique Marsellesa': 'ancla', 'Olympique Bullabesa': 'ancla', 'Montepelado': 'montana',
    'Ángeles Caídos': 'aguila', 'Nueva York Cheesecake': 'puente', 'Feyenoord de Rottendam': 'barco',
    'Universitario de la U': 'buho',
}
