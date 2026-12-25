# -*- coding: utf-8 -*-
"""La ciudad deportiva con la que arranca cada club: el nivel general, lo que tiene mejor («+») y lo que tiene descuidado («-»).
El que no esté aquí la saca de su prestigio y de su nombre, siempre la misma (ciudad.niveles_de_club). Es solo el punto de partida:
cada instalación da ventaja por lo que se construya de ahí en adelante, así que nadie empieza favorecido."""

CIUDADES = {
    # Inglaterra
    'Manchester Billete': '4 -plaza', 'Arsenal Pechofrio': '4 -clinica', 'Pool de Higado': '4 -gimnasio',
    'City Rojo': '3 +estadio +tienda +academia -entrenamiento', 'Chelsea Guarderia': '3 +academia +ojeadores -estadio',
    'Spurs sin Copas': '3 +estadio +entrenamiento -residencia', 'Newcastle Petrodolar': '3 +estadio +plaza -entrenamiento',
    'Aston Villano': '3 +estadio -tienda', 'Nottingham Deforestado': '2 +estadio +plaza', 'Brighton Algoritmo': '3 +ojeadores +analisis -estadio',
    'Crystal Palacete': '2 +academia +ojeadores', 'Everton Caramelo': '3 +estadio -tienda -analisis',
    'Leeds Champion': '2 +estadio +plaza', 'Sunderland Til-I-Get-Back': '2 +estadio +academia', 'Southampton Santitos': '2 +academia +ojeadores',
    'Leicester Milagrito': '2 +entrenamiento', 'Middlesbrough-ugh': '2 -tienda', 'Burnley Express': '2 -plaza', 'Sheffield United-Aires': '2 -academia',
    'West Bromista': '2 -tienda', 'Norwich Canarito': '2 +academia -estadio', 'Ipswich Tractorista': '2 -gimnasio', 'Luton Towner': '1 +plaza',
    'Wrexham Hollywood': '1 +tienda +tienda +residencia',
    # España
    'Real Vardrid': '4 -academia', 'FC Farcelona': '4 -residencia', 'Patetico de Madriz': '4 -academia -plaza',
    'Gordona': '2 +analisis +ojeadores', 'Real Suciedad': '3 +academia +entrenamiento -tienda', 'Flaco de bilbao': '3 +academia +estadio -ojeadores',
    'Submarino Oxidado': '3 +academia +clinica -estadio', 'Betis Manque Pierda': '3 +estadio +plaza -entrenamiento',
    'Sevilla Sin Monchi': '3 +estadio -ojeadores', 'Valencia Sin Estadio': '3 +academia -estadio -tienda', 'Celta de Viejo': '2 +academia +academia',
    'Rayo Vallecansado': '1 +plaza +plaza +estadio', 'Depor Tivo': '2 +estadio', 'Real Racing Acelerado': '2 -tienda',
    'Malaga Boqueron': '2 -tienda', 'Sporting Fabada': '2 +academia', 'Real Zaragozo Maño': '2 -clinica', 'Las Palma-Hand': '2 +academia -gimnasio',
    'UD Almeríaso': '2 -plaza',
    # Italia
    'Piamonte Calcio': '4 -plaza', 'Inter de Milan Roto': '4 -academia', 'Milan Abuelo': '3 +estadio +clinica +tienda -academia',
    'Napoli Pizzeria': '3 +estadio +plaza -entrenamiento', 'Roma Imperio Caido': '3 +estadio +plaza -clinica',
    'Lazio Aguila Calva': '3 +estadio -tienda', 'Atalanta Diosa Cansada': '3 +academia +ojeadores -tienda',
    'Fiorentina Violeta Marchita': '3 +entrenamiento -analisis', 'Bologna Mortadela': '2 +estadio +residencia', 'Como Lago Rico': '2 +residencia +residencia -estadio',
    'Torino Granate Triste': '2 +academia', 'Genoa Pesto': '2 +estadio +plaza', 'Sampdoria Sin Mancini': '2 +estadio -analisis', 'Palermo Cannolo': '2 +estadio -tienda',
    'Bari Focaccia': '1 +estadio +estadio +plaza',
    # Brasil
    'Flamenguito': '4 -clinica', 'Palmerinha': '4 -plaza', 'Botaagua': '3 +ojeadores -academia', 'Don Pablo': '3 +estadio +academia -tienda',
    'Flumando': '3 +academia -entrenamiento', 'Gremiont': '3 +estadio -analisis', 'Corinchados': '3 +estadio +tienda -residencia',
    'Colorado Desteñido': '3 +estadio -tienda', 'Galo Cansado': '3 +estadio +entrenamiento -analisis', 'Cruzeiro Endeudado': '3 +estadio -tienda',
    'Bahía Citizen': '3 +ojeadores +plaza -tienda', 'Santos Dumont': '2 +academia +academia +tienda', 'Vasco da Goma': '2 +plaza',
    'Fortaleza de Naipes': '2 +estadio', 'Furacão Paranaense Apagado': '2 +entrenamiento +estadio', 'Sport Sin Arrecife': '2 -analisis', 'Ceará Sin Cera': '1 +estadio +estadio',
    # Argentina
    'Boca Grande': '3 +estadio +plaza +tienda -analisis', 'River Au': '3 +estadio +academia +entrenamiento -residencia',
    'Corriendo': '3 +estadio -academia', 'Desindependiente': '2 +estadio +academia', 'San Lorenzont': '2 +plaza +academia',
    'Talleres de tallarines': '3 +ojeadores -plaza', 'Pincharratas de La Plata': '2 +entrenamiento +clinica', 'Vélez Sarsfall': '2 +academia +academia +estadio',
    'Rosario Canalla': '2 +estadio +plaza', 'Lanús Granate Oxidado': '2 +academia +estadio', 'Argentinos Juniorsitos': '2 +academia +academia -estadio',
    'Huracán Brisa': '2 +plaza -analisis', 'Newells Old Boys B': '2 +academia +academia', 'Belgrano de Cordillera': '2 +plaza',
    # Colombia
    'Narconal': '3 +estadio +plaza -clinica', 'Pobres Vagos': '2 +estadio +tienda', 'ABerica de Cali': '2 +estadio +plaza',
    'Junior daddy': '3 -academia', 'Deportivo Casi': '2 +academia +estadio +estadio', 'Independiente Chanda fe': '2 +plaza +academia',
    'Deportes Llorima': '2 -tienda', 'Once Faldas': '2 +estadio -tienda', 'Poderoso de la Montaña Rusa': '2 +estadio +plaza', 'Leopardos Desmanchados': '1 +entrenamiento',
    'Matecaña Averiada': '1 +estadio +estadio', 'Volcánico Apagado de Pasto': '1 +residencia', 'Cúcuta Motilón Quebrado': '1 +estadio +estadio',
    'Real Cartagenero': '1 +plaza', 'Equidad Segundita': '1 +analisis', 'Fortaleza Sin Título': '1 +academia +academia',
    # Uruguay
    'Penarol Roto': '3 +plaza -analisis', 'Nacionall de Montevideo': '2 +academia +estadio +tienda', 'Defensor Esporting': '1 +academia +academia',
    'Danubio Seco': '1 +academia +academia', 'Liverpul Uruguayo': '1 +academia +ojeadores', 'Wanderers Perdidos': '1 +plaza', 'Racing Sin Frenos': '1 +academia',
    'Cerro Largo Larguisimo': '1 +estadio', 'Boston Rivera': '1 +ojeadores +ojeadores', 'River Platita': '1 +academia', 'Cerro Bajo': '1 +estadio +estadio',
    'Juventud de las Piedritas': '1 +residencia',
    # Ecuador
    'Barcelona Falso de Guayaquil': '2 +estadio +estadio +tienda', 'Liga de Quito Rota': '3 -academia', 'Emelec Sin Luz': '2 +estadio -clinica',
    'Independiente del Valle de Lagrimas': '2 +academia +academia +entrenamiento +residencia', 'Aucas Ausentes': '1 +estadio +plaza',
    'El Nacional Importado': '1 +academia +academia', 'Deportivo Cuenca Seca': '1 +plaza', 'Universidad Catolica Atea': '1 +academia', 'Orense Sin Oro': '1 +residencia',
    'Delfin Varado': '1 +estadio', 'Tecnico Universitario Repitente': '1 +analisis', 'Mushuc Ruina': '1 +estadio +tienda',
    # Alemania
    'Bayerna de Munich': '4 -plaza', 'Borussia Dormund': '3 +estadio +academia +plaza -gimnasio', 'Bayer Neverkusen': '3 +ojeadores +clinica -estadio',
    'Leipzig Te Da Alas': '3 +analisis +academia -plaza', 'Stuttgarra': '3 +estadio +academia -tienda', 'Salchicha de Frankfurt': '3 +ojeadores +plaza -residencia',
    'Mönchen-Trabalenguas': '3 -analisis', 'Hamburguesa SV': '3 -clinica', 'Músicos de Bremen': '2 +estadio +plaza', 'Colonia Perfume': '2 +estadio +tienda +academia',
    'Unión Sin Muro': '2 +plaza +plaza -tienda', 'Schalke Cero Puntos': '3 +academia +estadio -tienda', 'Lobos de Wolfsburgo': '3 +entrenamiento -plaza',
    'Berlina Rellena': '2 +estadio +estadio', 'Sankt Pirata': '1 +tienda +tienda +plaza +estadio', 'Hannover 69': '2 +estadio', 'Kaiser Chucrut': '2 +estadio -academia',
    'Nuremberguer': '2 +academia',
    # Francia
    'Paris Saint-Gayman': '4 -plaza', 'Olympique Marsellesa': '3 +estadio +plaza -academia', 'Olympique Leonés': '3 +academia +estadio -analisis',
    'Mónaco Casino': '3 +academia +ojeadores -estadio -plaza', 'Lila': '3 +ojeadores -plaza', 'Lens de Contacto': '2 +estadio +plaza', 'Los Renos': '2 +academia +academia',
    'Nice Try': '2 +entrenamiento +estadio', 'Estrasbús': '2 +academia', 'Too Loose': '2 +analisis +academia', 'El Otro París': '2 +ojeadores -estadio', 'Brestido': '1 +plaza +estadio',
    'San Esteban': '2 +estadio +tienda', 'Nantes y Después': '2 +academia +estadio',
    # Arabia
    'Al-Hilo': '3 +residencia +clinica +entrenamiento -academia', 'Al-Siuuu': '3 +tienda +residencia -academia', 'Al-Adrenalina': '3 +estadio +plaza -academia',
    'Al-Alhelí': '3 +estadio +gimnasio -ojeadores', 'Al-Casino': '3 +residencia -plaza', 'Al-Diario': '2 +residencia', 'Al-Champú': '2 -plaza', 'Neón': '2 +analisis +analisis',
    'Al-Etiqueta': '2 +ojeadores -estadio', 'Al-Taburete': '1 +residencia', 'Al-Fatal': '1 +clinica', 'Al-Colegio': '1 +academia +estadio',
    # Estados Unidos
    'Inter Mi Ami': '3 +tienda +residencia -estadio', 'Galaxia Lejana': '3 +academia -analisis', 'Ángeles Caídos': '3 +plaza -academia',
    'Chicago en Llamas': '2 +estadio', 'Atlanta Desunida': '3 +estadio +entrenamiento -clinica', 'Seattle Sin Dormir': '2 +estadio +plaza +gimnasio',
    'Nueva York Cheesecake': '2 +analisis +ojeadores -estadio', 'Red Bull Sin Alas': '2 +academia +academia -tienda', 'Orlando Mickey': '2 +tienda',
    'Toronto Raptado': '2 +residencia', 'Vancouver Bajo Cero': '2 +gimnasio', 'Colón Perdido': '2 +entrenamiento',
}
ALIAS = {'Girona Sorpresa': 'Gordona', 'Athletic de Bilbao': 'Flaco de bilbao'}
