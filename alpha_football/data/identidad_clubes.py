# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Identidad de los clubes: colores del uniforme y dorsal principal.

FICHAS: nombre del juego -> (color principal, secundario, diseño, pantalón, medias, dorsal).
El comentario trae el club real y la figura que lleva el dorsal. Fuente: artículo de cada club
en Wikipedia en inglés (uniforme y plantilla 2026-27 en Europa, 2026 en América), corregido a mano
donde el recuadro del uniforme trae el color de debajo del dibujo (rayas, bandas...).
Los filiales y segundas usan los del club real. Lo usa alpha_football/identidad.py.
"""
DISENOS = ('liso', 'rayas', 'franjas', 'banda', 'mitades', 'ajedrez', 'mangas', 'franja')

FICHAS = {
    # Premier League
    'Manchester Billete': ('#8EC9F0', '#FFFFFF', 'liso', '#FFFFFF', '#8EC9F0', 9),  # Manchester City: Haaland
    'Arsenal Pechofrio': ('#D50000', '#FFFFFF', 'mangas', '#FFFFFF', '#D50000', 7),  # Arsenal: Saka
    'Pool de Higado': ('#C8102E', '#FFFFFF', 'liso', '#C8102E', '#C8102E', 4),  # Liverpool: Van Dijk
    'City Rojo': ('#DA291C', '#FFFFFF', 'liso', '#FFFFFF', '#111111', 8),  # Manchester United: Bruno Fernandes
    'Chelsea Guarderia': ('#14349B', '#FFFFFF', 'liso', '#14349B', '#FFFFFF', 10),  # Chelsea: Palmer
    'Spurs sin Copas': ('#FFFFFF', '#0B1F4D', 'liso', '#0B1F4D', '#FFFFFF', 17),  # Tottenham: Romero
    'Newcastle Petrodolar': ('#111111', '#FFFFFF', 'rayas', '#111111', '#111111', 39),  # Newcastle: Guimarães
    'Aston Villano': ('#7A1530', '#9FC5E8', 'mangas', '#FFFFFF', '#9FC5E8', 27),  # Aston Villa: Rogers
    'Nottingham Deforestado': ('#D71921', '#FFFFFF', 'liso', '#FFFFFF', '#D71921', 10),  # Nottingham Forest: Gibbs-White
    'Brighton Algoritmo': ('#1151C9', '#FFFFFF', 'rayas', '#FFFFFF', '#FFFFFF', 22),  # Brighton: Mitoma
    'Crystal Palacete': ('#1B458F', '#C4122E', 'rayas', '#1B458F', '#1B458F', 20),  # Crystal Palace: Wharton
    'Everton Caramelo': ('#0033A0', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Everton: Grealish
    # LaLiga
    'Real Vadrid': ('#FFFFFF', '#2B2B6F', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Real Madrid: Mbappé
    'FC Farcelona': ('#A50044', '#004D98', 'rayas', '#004D98', '#004D98', 10),  # Barcelona: Lamine Yamal
    'Patetico de Madriz': ('#D0142C', '#FFFFFF', 'rayas', '#1B3A8C', '#D0142C', 19),  # Atlético de Madrid: Julián Álvarez
    'Gordona': ('#D0142C', '#FFFFFF', 'rayas', '#0042B0', '#FFFFFF', 8),  # Girona: Beltrán
    'Real Suciedad': ('#0B57C9', '#FFFFFF', 'rayas', '#FFFFFF', '#FFFFFF', 10),  # Real Sociedad: Oyarzabal
    'Flaco de bilbao': ('#DA1A32', '#FFFFFF', 'rayas', '#111111', '#111111', 10),  # Athletic Club: Nico Williams
    'Submarino Oxidado': ('#FFE000', '#0B3D91', 'liso', '#FFE000', '#FFE000', 7),  # Villarreal: Gerard Moreno
    'Betis Manque Pierda': ('#0B8A4A', '#FFFFFF', 'rayas', '#FFFFFF', '#0B8A4A', 22),  # Real Betis: Isco
    'Sevilla Sin Monchi': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#D50000', 11),  # Sevilla: Vargas
    'Valencia Sin Estadio': ('#FFFFFF', '#111111', 'liso', '#111111', '#FFFFFF', 14),  # Valencia: Gayà
    'Celta de Viejo': ('#8AC3EE', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Celta: Iago Aspas
    'Rayo Vallecansado': ('#FFFFFF', '#D0142C', 'banda', '#FFFFFF', '#FFFFFF', 7),  # Rayo Vallecano: Isi Palazón
    # Liga BetPlay
    'Narconal': ('#0A7D3B', '#FFFFFF', 'rayas', '#FFFFFF', '#0A7D3B', 10),  # Atlético Nacional: James
    'Pobres Vagos': ('#0A3FA8', '#FFFFFF', 'liso', '#FFFFFF', '#0A3FA8', 9),  # Millonarios: Falcao
    'ABerica de Cali': ('#D50000', '#FFFFFF', 'liso', '#D50000', '#D50000', 10),  # América de Cali: Yeison Guzmán
    'Junior daddy': ('#D50000', '#FFFFFF', 'rayas', '#0B1F4D', '#FFFFFF', 10),  # Junior: Muriel
    'Deportivo Casi': ('#00875A', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 8),  # Deportivo Cali: Cuéllar
    'Independiente Chanda fe': ('#D50000', '#FFFFFF', 'mangas', '#FFFFFF', '#D50000', 9),  # Santa Fe: Hugo Rodallega
    'Deportes Llorima': ('#7A1530', '#F2C200', 'liso', '#7A1530', '#7A1530', 10),  # Tolima: Luis Sánchez
    'Once Faldas': ('#FFFFFF', '#0B7A3B', 'liso', '#FFFFFF', '#FFFFFF', 17),  # Once Caldas: Dayro Moreno
    'Poderoso de la Montaña Rusa': ('#D50000', '#0B1F4D', 'liso', '#0B1F4D', '#D50000', 10),  # Medellín: Juanfer Quintero
    'Leopardos Desmanchados': ('#FFDD00', '#0B6B3A', 'liso', '#FFDD00', '#FFDD00', 10),  # Bucaramanga: Sambueza
    'Matecaña Averiada': ('#FFE000', '#D50000', 'liso', '#D50000', '#D50000', 10),  # Deportivo Pereira: Sebastián Acosta
    'Volcánico Apagado de Pasto': ('#D50000', '#1B2A6B', 'rayas', '#1B2A6B', '#D50000', 36),  # Deportivo Pasto: Julián Quiñones
    # Brasileirão
    'Flamenguito': ('#C8102E', '#111111', 'franjas', '#FFFFFF', '#C8102E', 10),  # Flamengo: Arrascaeta
    'Palmerinha': ('#006437', '#FFFFFF', 'liso', '#FFFFFF', '#006437', 9),  # Palmeiras: Vitor Roque
    'Botaagua': ('#111111', '#FFFFFF', 'rayas', '#111111', '#111111', 10),  # Botafogo: Danilo
    'Don Pablo': ('#FFFFFF', '#D50000', 'franjas', '#FFFFFF', '#FFFFFF', 9),  # São Paulo: Calleri
    'Flumando': ('#7A1E3A', '#00613C', 'rayas', '#FFFFFF', '#FFFFFF', 7),  # Fluminense: Hulk
    'Gremiont': ('#0D80BF', '#111111', 'rayas', '#111111', '#FFFFFF', 10),  # Grêmio: Braithwaite
    'Corinchados': ('#FFFFFF', '#111111', 'liso', '#111111', '#FFFFFF', 10),  # Corinthians: Memphis Depay
    'Colorado Desteñido': ('#D50000', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Internacional: Alan Patrick
    'Galo Cansado': ('#111111', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 10),  # Atlético Mineiro: Scarpa
    'Cruzeiro Endeudado': ('#0033A0', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Cruzeiro: Matheus Pereira
    'Bahía Citizen': ('#FFFFFF', '#0057B8', 'liso', '#0057B8', '#D50000', 10),  # Bahia: Éverton Ribeiro
    'Vasco da Goma': ('#111111', '#FFFFFF', 'banda', '#111111', '#111111', 10),  # Vasco da Gama: Johan Rojas
    # Liga argentina
    'Boca Grande': ('#0A2A6B', '#F6C500', 'franja', '#0A2A6B', '#0A2A6B', 5),  # Boca Juniors: Paredes
    'River Au': ('#FFFFFF', '#D50000', 'banda', '#111111', '#FFFFFF', 10),  # River Plate: Ángel Correa
    'Corriendo': ('#75BDEB', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 9),  # Racing Club: Adrián Martínez
    'Desindependiente': ('#D50000', '#FFFFFF', 'liso', '#111111', '#D50000', 10),  # Independiente: Montiel
    'San Lorenzont': ('#1B2F7A', '#C8102E', 'rayas', '#1B2F7A', '#1B2F7A', 10),  # San Lorenzo: Alexis Cuello
    'Talleres de tallarines': ('#0B2A6B', '#FFFFFF', 'rayas', '#0B2A6B', '#FFFFFF', 8),  # Talleres: Fattori
    'Pincharratas de La Plata': ('#D50000', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 10),  # Estudiantes: Tiago Palacios
    'Vélez Sarsfall': ('#FFFFFF', '#0B3D91', 'banda', '#FFFFFF', '#FFFFFF', 22),  # Vélez: Lanzini
    'Rosario Canalla': ('#0B3D91', '#F6C500', 'rayas', '#0B3D91', '#0B3D91', 11),  # Rosario Central: Di María
    'Lanús Granate Oxidado': ('#7A1530', '#FFFFFF', 'liso', '#7A1530', '#7A1530', 10),  # Lanús: Marcelino Moreno
    'Argentinos Juniorsitos': ('#D50000', '#FFFFFF', 'liso', '#FFFFFF', '#D50000', 6),  # Argentinos Juniors: Franco Vázquez
    'Huracán Brisa': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Huracán: Óscar Romero
    # Copas (clubes sin liga propia)
    'Peñaroloso': ('#FFD100', '#111111', 'rayas', '#111111', '#111111', 10),  # Peñarol: Leonardo Fernández
    'Colo Colo Roto': ('#FFFFFF', '#111111', 'liso', '#111111', '#FFFFFF', 23),  # Colo-Colo: Arturo Vidal
    'Olimpia Abuelo': ('#FFFFFF', '#111111', 'franjas', '#FFFFFF', '#FFFFFF', 10),  # Olimpia: Derlis González
    'Bolivar Sin Aire': ('#5BB8E8', '#0B1F4D', 'liso', '#0B1F4D', '#5BB8E8', 10),  # Bolívar: Ramiro Vaca
    'Universitario de la U': ('#F1E3C0', '#7A1530', 'liso', '#F1E3C0', '#111111', 20),  # Universitario: Valera
    'Boca Amargo': ('#0A2A6B', '#F6C500', 'franja', '#0A2A6B', '#0A2A6B', 10),  # Boca Juniors: Cavani
    'Palmeirras': ('#006437', '#FFFFFF', 'liso', '#FFFFFF', '#006437', 15),  # Palmeiras: Gustavo Gómez
    'Bayerna de Munich': ('#DC052D', '#FFFFFF', 'liso', '#DC052D', '#DC052D', 9),  # Bayern München: Kane
    'Borussia Dormund': ('#FDE100', '#111111', 'liso', '#111111', '#111111', 9),  # Borussia Dortmund: Guirassy
    'Paris Saint-Gayman': ('#0A1F5C', '#D50032', 'banda', '#0A1F5C', '#0A1F5C', 10),  # PSG: Dembélé
    'Benfica Maldito': ('#E30613', '#FFFFFF', 'liso', '#FFFFFF', '#E30613', 14),  # Benfica: Pavlidis
    'Puerto FC': ('#00428C', '#FFFFFF', 'rayas', '#00428C', '#FFFFFF', 9),  # Porto: Samu
    'Sporting Sin Gyokeres': ('#00804A', '#FFFFFF', 'franjas', '#111111', '#00804A', 97),  # Sporting CP: Luis Suárez
    'Ajax de Amsterdamnada': ('#D2122E', '#FFFFFF', 'franja', '#FFFFFF', '#FFFFFF', 10),  # Ajax: Brandt
    'PSV Eindhofen': ('#E2001A', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 5),  # PSV: Perišić
    'Feyenoord de Rottendam': ('#D0021B', '#FFFFFF', 'mitades', '#111111', '#111111', 10),  # Feyenoord: Valente
    'Club Brujas': ('#0057B8', '#111111', 'rayas', '#111111', '#111111', 20),  # Club Brujas: Vanaken
    'Celtic de Glasgow Lluvioso': ('#018749', '#FFFFFF', 'franjas', '#FFFFFF', '#FFFFFF', 42),  # Celtic: McGregor
    'Galatasaray Kebab': ('#A90432', '#FDB912', 'mitades', '#A90432', '#A90432', 45),  # Galatasaray: Osimhen
    'Lata Bull Salzburgo': ('#D2003C', '#FFFFFF', 'mangas', '#FFFFFF', '#D2003C', 9),  # Salzburgo: el 9
    'Dinamo de Zagreb Ajedrez': ('#1C3F94', '#FFFFFF', 'liso', '#1C3F94', '#1C3F94', 9),  # Dinamo Zagreb: el 9
    'Shakhtar Donetsko': ('#F47B20', '#111111', 'rayas', '#111111', '#F47B20', 10),  # Shakhtar: el 10
    # Championship
    'Burnley Express': ('#6C1D45', '#8FC9F0', 'mangas', '#FFFFFF', '#8FC9F0', 24),  # Burnley: Cullen
    'Sheffield United-Aires': ('#EE2737', '#FFFFFF', 'rayas', '#111111', '#111111', 10),  # Sheffield United: O'Hare
    'Luton Towner': ('#F78F1E', '#0B1F4D', 'liso', '#0B1F4D', '#FFFFFF', 10),  # Luton Town: Donley
    'Leeds Champion': ('#FFFFFF', '#1D428A', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Leeds United: Harry Wilson
    'Sunderland Til-I-Get-Back': ('#E30613', '#FFFFFF', 'rayas', '#111111', '#E30613', 34),  # Sunderland: Xhaka
    'Middlesbrough-ugh': ('#E30613', '#FFFFFF', 'franjas', '#FFFFFF', '#E30613', 10),  # Middlesbrough: Morris
    'Leicester Milagrito': ('#0053A0', '#FFFFFF', 'liso', '#FFFFFF', '#0053A0', 3),  # Leicester City: Faes
    'Ipswich Tractorista': ('#0033A0', '#FFFFFF', 'mangas', '#FFFFFF', '#0033A0', 10),  # Ipswich Town: Enciso
    'Southampton Santitos': ('#D71920', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 10),  # Southampton: Azaz
    'Norwich Canarito': ('#FFF200', '#00A650', 'liso', '#00A650', '#FFF200', 23),  # Norwich City: McLean
    'West Bromista': ('#122F67', '#FFFFFF', 'rayas', '#FFFFFF', '#FFFFFF', 10),  # West Bromwich: Mikey Johnston
    'Wrexham Hollywood': ('#D50000', '#FFFFFF', 'liso', '#FFFFFF', '#D50000', 10),  # Wrexham: Windass
    # LaLiga2
    'Real Racing Acelerado': ('#FFFFFF', '#0B7A3B', 'liso', '#111111', '#111111', 10),  # Racing de Santander: Canales
    'Depor Tivo': ('#1E5AA8', '#FFFFFF', 'rayas', '#1E5AA8', '#1E5AA8', 10),  # Deportivo de La Coruña: Yeremay
    'UD Almeríaso': ('#E30613', '#FFFFFF', 'rayas', '#FFFFFF', '#E30613', 10),  # Almería: Arribas
    'Las Palma-Hand': ('#FFE000', '#0B3D91', 'liso', '#0B3D91', '#0B3D91', 20),  # Las Palmas: Kirian
    'Graná CF': ('#D50000', '#FFFFFF', 'franjas', '#1B2F8A', '#FFFFFF', 10),  # Granada: Pascual
    'Eibar Plus': ('#7A1B3C', '#13357B', 'rayas', '#13357B', '#13357B', 9),  # Eibar: Jon Bautista
    'Malaga Boqueron': ('#75B2E0', '#FFFFFF', 'rayas', '#1E4A9A', '#FFFFFF', 10),  # Málaga: Larrubia
    'Sporting Fabada': ('#E30613', '#FFFFFF', 'rayas', '#1B2F7A', '#E30613', 10),  # Sporting de Gijón: Gelabert
    'Real Zaragozo Maño': ('#FFFFFF', '#0B3D91', 'liso', '#0B3D91', '#FFFFFF', 9),  # Real Zaragoza: Sans
    'Valladolid Sin Fenomeno': ('#5B2A86', '#FFFFFF', 'rayas', '#FFFFFF', '#FFFFFF', 9),  # Real Valladolid: Ponceau
    'Leganes Pepinero': ('#FFFFFF', '#0B57C9', 'rayas', '#0B57C9', '#FFFFFF', 7),  # Leganés: Dani Rodríguez
    'Cadiz Chirigota': ('#FFE600', '#0B3D91', 'liso', '#0B3D91', '#FFE600', 10),  # Cádiz: Suso
    # Serie A
    'Piamonte Calcio': ('#FFFFFF', '#111111', 'rayas', '#FFFFFF', '#FFFFFF', 10),  # Juventus: Yıldız
    'Inter de Milan Roto': ('#0B3D91', '#111111', 'rayas', '#111111', '#111111', 10),  # Inter: Lautaro Martínez
    'Milan Abuelo': ('#D50000', '#111111', 'rayas', '#FFFFFF', '#111111', 11),  # Milan: Pulisic
    'Napoli Pizzeria': ('#12A0D7', '#FFFFFF', 'liso', '#FFFFFF', '#12A0D7', 8),  # Napoli: McTominay
    'Roma Imperio Caido': ('#8E1F2F', '#F0BC42', 'liso', '#8E1F2F', '#8E1F2F', 21),  # Roma: Dybala
    'Lazio Aguila Calva': ('#87D8F7', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Lazio: Zaccagni
    'Atalanta Diosa Cansada': ('#1E5BB8', '#111111', 'rayas', '#111111', '#111111', 17),  # Atalanta: De Ketelaere
    'Fiorentina Violeta Marchita': ('#582C83', '#FFFFFF', 'liso', '#582C83', '#582C83', 28),  # Fiorentina: Pedro Gonçalves
    'Bologna Mortadela': ('#A2123A', '#1A2F5A', 'rayas', '#FFFFFF', '#1A2F5A', 7),  # Bologna: Orsolini
    'Como Lago Rico': ('#1F4FA0', '#FFFFFF', 'liso', '#1F4FA0', '#1F4FA0', 10),  # Como: Nico Paz
    'Torino Granate Triste': ('#7A1E2E', '#FFFFFF', 'liso', '#FFFFFF', '#111111', 10),  # Torino: Vlašić
    'Genoa Pesto': ('#C8102E', '#0B1F4D', 'mitades', '#0B1F4D', '#0B1F4D', 32),  # Genoa: Frendrup
    # Serie B
    'Sampdoria Sin Mancini': ('#1B5FAE', '#FFFFFF', 'franjas', '#FFFFFF', '#1B5FAE', 10),  # Sampdoria: Insigne
    'Palermo Cannolo': ('#F4A6C0', '#111111', 'liso', '#111111', '#111111', 10),  # Palermo: Pohjanpalo
    'Bari Focaccia': ('#FFFFFF', '#D50000', 'liso', '#D50000', '#FFFFFF', 10),  # Bari: Manzari
    'Spezia Picante': ('#FFFFFF', '#111111', 'liso', '#111111', '#111111', 10),  # Spezia: Catania
    'Venezia Inundada': ('#111111', '#F26A1B', 'liso', '#111111', '#111111', 10),  # Venezia: Rrahmani
    'Empoli Empolvado': ('#0055B8', '#FFFFFF', 'liso', '#FFFFFF', '#0055B8', 21),  # Empoli: Yepes
    'Monza Pit Stop': ('#D50000', '#FFFFFF', 'liso', '#FFFFFF', '#D50000', 32),  # Monza: Pessina
    'Modena Balsamico': ('#FFD800', '#0B2A6B', 'liso', '#0B2A6B', '#0B2A6B', 10),  # Modena: Caso
    'Frosinone Congelado': ('#F5D000', '#0B3D91', 'liso', '#F5D000', '#F5D000', 10),  # Frosinone: Schmid
    'Catanzaro Lejano': ('#FFD800', '#D50000', 'rayas', '#D50000', '#D50000', 9),  # Catanzaro: Iemmello
    'Cesena Cenita': ('#FFFFFF', '#111111', 'liso', '#111111', '#FFFFFF', 9),  # Cesena: Shpendi
    'Padova Doctorado': ('#FFFFFF', '#C8102E', 'liso', '#C8102E', '#FFFFFF', 10),  # Padova: Papu Gómez
    # Segunda brasileña (las claves de las filiales viejas siguen para las partidas guardadas)
    'Sport Sin Arrecife': ('#C8102E', '#111111', 'franjas', '#111111', '#C8102E', 10),  # Sport Recife: Lucas Lima
    'Palmeiras de Sao Paulo B': ('#006437', '#FFFFFF', 'liso', '#FFFFFF', '#006437', 9),  # Palmeiras: Vitor Roque
    'Santos Dumont': ('#FFFFFF', '#111111', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Santos: Neymar
    'Ceará Sin Cera': ('#111111', '#FFFFFF', 'rayas', '#111111', '#111111', 10),  # Ceará: Vina
    'Cruzeiro do Sul B': ('#0033A0', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Cruzeiro: Matheus Pereira
    'Fortaleza de Naipes': ('#1B3A8C', '#D50000', 'franjas', '#1B3A8C', '#FFFFFF', 10),  # Fortaleza: Crispim
    'Corithians-SP B': ('#FFFFFF', '#111111', 'liso', '#111111', '#FFFFFF', 10),  # Corinthians: Memphis Depay
    'Juventude Jubilada': ('#00703C', '#FFFFFF', 'rayas', '#FFFFFF', '#00703C', 10),  # Juventude: Alan Kardec
    'Atletico Minera B': ('#111111', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 10),  # Atlético Mineiro: Scarpa
    'Avaí que Voy': ('#0055B8', '#FFFFFF', 'rayas', '#FFFFFF', '#0055B8', 9),  # Avaí: Vágner Love
    'Vasco da Gama B': ('#111111', '#FFFFFF', 'banda', '#111111', '#111111', 10),  # Vasco da Gama: Johan Rojas
    'Furacão Paranaense Apagado': ('#C8102E', '#111111', 'rayas', '#111111', '#111111', 9),  # Athletico Paranaense: Viveros
    'Coxa Branca Flaca': ('#FFFFFF', '#00573F', 'franjas', '#111111', '#FFFFFF', 10),  # Coritiba: Josué
    'Goiás Esmeralda Falsa': ('#00703C', '#FFFFFF', 'liso', '#FFFFFF', '#00703C', 10),  # Goiás: Wellington Rato
    'Tigre Carbonizado de Criciúma': ('#FBC500', '#111111', 'rayas', '#111111', '#111111', 10),  # Criciúma: Otero
    'Coelho Mineiro Cansado': ('#00843D', '#111111', 'rayas', '#111111', '#00843D', 9),  # América Mineiro: Mastriani
    'Chapecoense Verdinha': ('#007744', '#FFFFFF', 'liso', '#FFFFFF', '#007744', 10),  # Chapecoense: Bolasie
    # Segunda argentina (filiales y ascenso)
    'Godoy Cruz y Raya': ('#1B3A8C', '#FFFFFF', 'rayas', '#1B3A8C', '#1B3A8C', 9),  # Godoy Cruz: Martín Pino
    'San Lorenzo de Boedo B': ('#1B2F7A', '#C8102E', 'rayas', '#1B2F7A', '#1B2F7A', 10),  # San Lorenzo: Gulli
    'Torito de Mataderos': ('#111111', '#00843D', 'rayas', '#111111', '#111111', 10),  # Nueva Chicago: Alejo González
    'Velez Sarfield Junior': ('#FFFFFF', '#0B3D91', 'banda', '#FFFFFF', '#FFFFFF', 22),  # Vélez: Lanzini
    'Deportivo Morrón': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#D50000', 9),  # Deportivo Morón: Contreras
    'Estudiantes de la Plata B': ('#D50000', '#FFFFFF', 'rayas', '#111111', '#FFFFFF', 9),  # Estudiantes: Carrillo
    'Newells Old Boys B': ('#C8102E', '#111111', 'mitades', '#111111', '#111111', 10),  # Newell's Old Boys: Acuña
    'Tigre de Victoria B': ('#1B3A8C', '#D50000', 'banda', '#1B3A8C', '#1B3A8C', 10),  # Tigre: Saralegui
    'Belgrano de Cordillera': ('#6CC0EE', '#FFFFFF', 'liso', '#111111', '#111111', 10),  # Belgrano: Zelarayán
    'Colón Sabalero Hundido': ('#C8102E', '#111111', 'mitades', '#111111', '#111111', 10),  # Colón: Bernardi
    'Quilmes Cervecero': ('#FFFFFF', '#0B2A6B', 'liso', '#0B2A6B', '#FFFFFF', 10),  # Quilmes: el enganche
    'Chacarita Funebrera': ('#D50000', '#111111', 'rayas', '#111111', '#111111', 10),  # Chacarita Juniors: el enganche
    'Santo Tucumano Pecador': ('#D50000', '#FFFFFF', 'rayas', '#111111', '#D50000', 10),  # San Martín de Tucumán: el enganche
    'Ferro Carril Oxidado': ('#00572D', '#FFFFFF', 'liso', '#FFFFFF', '#00572D', 10),  # Ferro Carril Oeste: el enganche
    'Atlanta Bohemio Sin Plata': ('#F6C500', '#0B2A6B', 'rayas', '#0B2A6B', '#0B2A6B', 10),  # Atlanta: el enganche
    # Torneo BetPlay
    'Equidad Segundita': ('#00693E', '#FFFFFF', 'liso', '#FFFFFF', '#00693E', 10),  # La Equidad: el enganche
    'Real Cartagenero': ('#FFE000', '#1F30A0', 'liso', '#1F30A0', '#FFE000', 10),  # Real Cartagena: Montero
    'Chicó Filial Sub-23': ('#0B1F4D', '#FFFFFF', 'ajedrez', '#0B1F4D', '#FFFFFF', 10),  # Boyacá Chicó: Cabrera
    'Fortaleza Sin Título': ('#1B3A8C', '#FFFFFF', 'liso', '#FFFFFF', '#1B3A8C', 10),  # Fortaleza: Velásquez
    'Leones del Valle B': ('#1D4DF3', '#FFFFFF', 'liso', '#FFFFFF', '#1D4DF3', 10),  # Orsomarso: Ruiz
    'Valledupar Junior B': ('#2F8053', '#FFFFFF', 'liso', '#FFFFFF', '#2F8053', 10),  # Valledupar: el enganche
    'Cúcuta Motilón Quebrado': ('#D50000', '#111111', 'rayas', '#111111', '#D50000', 10),  # Cúcuta Deportivo: Berdugo
    'Quindío Cafetero Frío': ('#00A859', '#F2C200', 'liso', '#00572D', '#00572D', 10),  # Deportes Quindío: Reina
    'Huila Opita Caliente': ('#FFE000', '#00803C', 'rayas', '#00803C', '#FFE000', 10),  # Atlético Huila: el enganche
    'Patriotas Sin Patria': ('#EA1515', '#FFFFFF', 'liso', '#EA1515', '#EA1515', 10),  # Patriotas: Álvarez
    'Real Santander Sin Real': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Real Santander: Mendoza
    'Bogotá FC Trancón': ('#FFE600', '#111111', 'liso', '#111111', '#FFE600', 7),  # Bogotá FC: Aladesanmi
    # Liga uruguaya
    'Penarol Roto': ('#FFD100', '#111111', 'rayas', '#111111', '#111111', 10),  # Peñarol: Leonardo Fernández
    'Nacionall de Montevideo': ('#FFFFFF', '#0B2A6B', 'liso', '#0B2A6B', '#FFFFFF', 10),  # Nacional: Botta
    'Defensor Esporting': ('#5B2A86', '#FFFFFF', 'liso', '#FFFFFF', '#5B2A86', 9),  # Defensor Sporting: Machado
    'Danubio Seco': ('#FFFFFF', '#111111', 'banda', '#FFFFFF', '#FFFFFF', 10),  # Danubio: Peralta
    'Liverpul Uruguayo': ('#1B3A8C', '#111111', 'rayas', '#111111', '#111111', 16),  # Liverpool (Montevideo): Acosta
    'Wanderers Perdidos': ('#111111', '#FFFFFF', 'rayas', '#111111', '#111111', 10),  # Montevideo Wanderers: Cosentino
    'Racing Sin Frenos': ('#00803C', '#FFFFFF', 'rayas', '#FFFFFF', '#00803C', 22),  # Racing (Montevideo): Fernández
    'Cerro Largo Larguisimo': ('#1B3A8C', '#FFFFFF', 'rayas', '#FFFFFF', '#FFFFFF', 10),  # Cerro Largo: Pandiani
    'Boston Rivera': ('#00803C', '#D50000', 'rayas', '#FFFFFF', '#00803C', 10),  # Boston River: Amado
    'River Platita': ('#D50000', '#FFFFFF', 'rayas', '#111111', '#111111', 10),  # River Plate (Montevideo): Vera
    'Cerro Bajo': ('#6CC0EE', '#FFFFFF', 'rayas', '#FFFFFF', '#FFFFFF', 10),  # Cerro: Alemán
    'Juventud de las Piedritas': ('#0B3D91', '#FFFFFF', 'franjas', '#FFFFFF', '#0B3D91', 10),  # Juventud de Las Piedras: Larregui
    # Segunda uruguaya
    'Fenix Quemado': ('#FFFFFF', '#5B2A86', 'liso', '#5B2A86', '#FFFFFF', 10),  # Fénix: Vicente
    'Rampla Juniors Seniors': ('#00803C', '#D50000', 'rayas', '#111111', '#00803C', 10),  # Rampla Juniors: Mezquida
    'Deportivo Mal Donado': ('#00803C', '#D50000', 'liso', '#FFFFFF', '#00803C', 10),  # Deportivo Maldonado: Noble
    'Atenas Sin Olimpo': ('#FFD800', '#0B2A6B', 'rayas', '#0B2A6B', '#0B2A6B', 10),  # Atenas de San Carlos: el enganche
    'Tacuarembomba': ('#D50000', '#FFFFFF', 'liso', '#111111', '#FFFFFF', 10),  # Tacuarembó: González
    'Uruguay Montevideo Chiquito': ('#6CC0EE', '#FFFFFF', 'liso', '#111111', '#FFFFFF', 10),  # Uruguay Montevideo: el enganche
    'Colon Irritable': ('#D50000', '#FFFFFF', 'mitades', '#FFFFFF', '#D50000', 10),  # Colón (Uruguay): el enganche
    'Rentistas Sin Renta': ('#EE1C25', '#FFFFFF', 'liso', '#FFFFFF', '#EE1C25', 10),  # Rentistas: Sosa
    'Sud America del Norte': ('#FF6A00', '#111111', 'liso', '#111111', '#111111', 10),  # Sud América: Giménez
    'Villa Espanola Portuguesa': ('#D50000', '#FFD800', 'rayas', '#111111', '#D50000', 10),  # Villa Española: el enganche
    'Central Espanol Periferico': ('#FFFFFF', '#D50000', 'banda', '#0B2A6B', '#0B2A6B', 10),  # Central Español: Muniz
    'Albion Abuelito': ('#181146', '#D50000', 'mitades', '#181146', '#181146', 10),  # Albion: Airala
    # LigaPro
    'Barcelona Falso de Guayaquil': ('#FFD800', '#111111', 'liso', '#111111', '#111111', 10),  # Barcelona SC: Damián Díaz
    'Liga de Quito Rota': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#FFFFFF', 10),  # LDU Quito: Alvarado
    'Emelec Sin Luz': ('#1B3A8C', '#B1B1B1', 'liso', '#1B3A8C', '#1B3A8C', 10),  # Emelec: la figura eléctrica
    'Independiente del Valle de Lagrimas': ('#111111', '#1B5FC9', 'rayas', '#111111', '#111111', 10),  # Independiente del Valle: Sornoza
    'Aucas Ausentes': ('#FFD800', '#D50000', 'rayas', '#D50000', '#D50000', 10),  # Aucas: Preciado
    'El Nacional Importado': ('#D50000', '#0B2A6B', 'liso', '#D50000', '#D50000', 10),  # El Nacional: Borja
    'Deportivo Cuenca Seca': ('#D50000', '#111111', 'liso', '#111111', '#111111', 10),  # Deportivo Cuenca: Ibarra
    'Universidad Catolica Atea': ('#87CEEB', '#FFFFFF', 'liso', '#87CEEB', '#87CEEB', 10),  # Universidad Católica (Ecuador): Martínez
    'Orense Sin Oro': ('#00572D', '#FFFFFF', 'liso', '#FFFFFF', '#00572D', 10),  # Orense: Parrales
    'Delfin Varado': ('#0B2A9B', '#FFD800', 'liso', '#0B2A9B', '#0B2A9B', 10),  # Delfín: Luna
    'Tecnico Universitario Repitente': ('#D50000', '#FFFFFF', 'liso', '#FFFFFF', '#D50000', 10),  # Técnico Universitario: Bocanegra
    'Mushuc Ruina': ('#7A0C1E', '#FFFFFF', 'liso', '#7A0C1E', '#7A0C1E', 10),  # Mushuc Runa: Mina
    # Serie B de Ecuador
    'Cumbaya Bailongo': ('#0B3D91', '#FFFFFF', 'liso', '#FFFFFF', '#0B3D91', 10),  # Cumbayá: Tapia
    'Imbabura Sin Hielo': ('#FFFFFF', '#1B5FC9', 'mangas', '#1B5FC9', '#FFFFFF', 10),  # Imbabura: Espinoza
    'Chacaritas Chiquitas': ('#D50000', '#111111', 'rayas', '#111111', '#111111', 10),  # Chacaritas: el enganche
    'Gualaceo Paseo': ('#FFD800', '#0625B9', 'liso', '#0625B9', '#FFD800', 10),  # Gualaceo: Preciado
    'Independiente Juniors Panales': ('#1C39BB', '#111111', 'rayas', '#111111', '#111111', 10),  # Independiente Juniors: Carcelén
    '9 de Octubre Feriado': ('#FFFFFF', '#0B3D91', 'liso', '#0B3D91', '#FFFFFF', 10),  # 9 de Octubre: el enganche
    'Guayaquil City Village': ('#99D4FE', '#0B2A6B', 'liso', '#FFFFFF', '#FFFFFF', 9),  # Guayaquil City: Palma
    'Vargas Torres Chuecas': ('#00803C', '#FFFFFF', 'liso', '#FFFFFF', '#00803C', 10),  # Vargas Torres: el enganche
    'San Antonio Sin Novia': ('#CC0000', '#111111', 'liso', '#111111', '#111111', 10),  # San Antonio: Hernández
    'Buhos Desvelados ULVR': ('#000080', '#F2C200', 'liso', '#000080', '#000080', 10),  # Búhos ULVR: el enganche
    'Olmedo Con Miedo': ('#0B3DD1', '#D50000', 'rayas', '#FFFFFF', '#D50000', 10),  # Olmedo: Álvarez
    'Macara Macarena': ('#87CEFA', '#0033CC', 'mangas', '#FFFFFF', '#87CEFA', 10),  # Macará: Miranda
    # Bundesliga
    'Leipzig Te Da Alas': ('#FFFFFF', '#DD0741', 'liso', '#DD0741', '#FFFFFF', 4),  # RB Leipzig: Orbán
    'Bayer Neverkusen': ('#E32221', '#111111', 'liso', '#111111', '#111111', 10),  # Bayer Leverkusen: Tillman
    'Stuttgarra': ('#FFFFFF', '#E32219', 'franjas', '#FFFFFF', '#FFFFFF', 26),  # VfB Stuttgart: Undav
    'Salchicha de Frankfurt': ('#111111', '#E1000F', 'liso', '#111111', '#111111', 9),  # Eintracht Frankfurt: Burkardt
    'Mönchen-Trabalenguas': ('#FFFFFF', '#00853E', 'liso', '#FFFFFF', '#FFFFFF', 11),  # Borussia Mönchengladbach: Kleindienst
    'Hamburguesa SV': ('#FFFFFF', '#0A3A86', 'liso', '#E30613', '#0A3A86', 20),  # Hamburgo: Fábio Vieira
    'Músicos de Bremen': ('#009655', '#FFFFFF', 'liso', '#FFFFFF', '#009655', 6),  # Werder Bremen: Stage
    'Colonia Perfume': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Colonia: El Mala
    'Unión Sin Muro': ('#EB1923', '#FFFFFF', 'liso', '#FFFFFF', '#EB1923', 8),  # Union Berlin: Khedira
    'Schalke Cero Puntos': ('#004D9D', '#FFFFFF', 'liso', '#FFFFFF', '#004D9D', 10),  # Schalke 04: Džeko
    # 2. Bundesliga
    'Lobos de Wolfsburgo': ('#65B32E', '#FFFFFF', 'liso', '#FFFFFF', '#65B32E', 27),  # Wolfsburgo: Arnold
    'Berlina Rellena': ('#005CA9', '#FFFFFF', 'rayas', '#FFFFFF', '#005CA9', 7),  # Hertha BSC: Brekalo
    'Sankt Pirata': ('#5C3A2E', '#FFFFFF', 'liso', '#5C3A2E', '#5C3A2E', 10),  # St. Pauli: Hrgota
    'Hannover 69': ('#C8102E', '#111111', 'liso', '#111111', '#111111', 10),  # Hannover 96: Hartel
    'Kaiser Chucrut': ('#E30019', '#FFFFFF', 'liso', '#E30019', '#E30019', 7),  # Kaiserslautern: Ritter
    'Nuremberguer': ('#8E1B2E', '#111111', 'liso', '#111111', '#8E1B2E', 10),  # Núremberg: Justvan
    'Bochumbia': ('#005BA4', '#FFFFFF', 'liso', '#FFFFFF', '#005BA4', 14),  # Bochum: Steuckers
    'Darmstadtica': ('#004E9E', '#FFFFFF', 'liso', '#FFFFFF', '#FFFFFF', 9),  # Darmstadt 98: Lee Ho-jae
    'Heidi-nheim': ('#E2001A', '#003B79', 'liso', '#003B79', '#E2001A', 6),  # Heidenheim: Mainka
    'Holstein Quién': ('#005EB8', '#FFFFFF', 'liso', '#FFFFFF', '#D50000', 10),  # Holstein Kiel: Therkelsen
    'Dinamo Dresdentista': ('#FFD400', '#111111', 'liso', '#111111', '#FFD400', 10),  # Dynamo Dresden: Lemmer
    'Karlsruido': ('#0A4DA2', '#FFFFFF', 'liso', '#FFFFFF', '#0A4DA2', 10),  # Karlsruher SC: Wanitzek
    # Ligue 1
    'Olympique Marsellesa': ('#FFFFFF', '#2FAEE0', 'liso', '#FFFFFF', '#FFFFFF', 23),  # Olympique de Marseille: Højbjerg
    'Olympique Leonés': ('#FFFFFF', '#0B2A9B', 'banda', '#FFFFFF', '#FFFFFF', 8),  # Olympique Lyonnais: Tolisso
    'Mónaco Casino': ('#E51B23', '#FFFFFF', 'mitades', '#E51B23', '#FFFFFF', 6),  # AS Monaco: Zakaria
    'Lila': ('#E01E13', '#201751', 'liso', '#201751', '#E01E13', 21),  # Lille: André
    'Lens de Contacto': ('#EC1C24', '#FFD200', 'rayas', '#111111', '#EC1C24', 10),  # Lens: Thauvin
    'Los Renos': ('#E13327', '#111111', 'liso', '#111111', '#111111', 10),  # Rennes: Blas
    'Nice Try': ('#D50000', '#111111', 'rayas', '#111111', '#111111', 10),  # Nice: Diop
    'Estrasbús': ('#009FE3', '#FFFFFF', 'liso', '#FFFFFF', '#009FE3', 9),  # Strasbourg: Panichelli
    'Too Loose': ('#3E2D84', '#FFFFFF', 'liso', '#3E2D84', '#3E2D84', 15),  # Toulouse: Dønnum
    'El Otro París': ('#0B1A4A', '#7EC8F2', 'liso', '#0B1A4A', '#0B1A4A', 10),  # Paris FC: Kebbal
    'Brestido': ('#E2001A', '#FFFFFF', 'liso', '#FFFFFF', '#E2001A', 19),  # Brest: Ajorque
    # Ligue 2
    'San Esteban': ('#00985F', '#FFFFFF', 'liso', '#FFFFFF', '#00985F', 22),  # Saint-Étienne: Davitashvili
    'Nantes y Después': ('#FCE300', '#00803D', 'liso', '#FCE300', '#FCE300', 8),  # Nantes: Lepenant
    'Champaña de Reims': ('#D50000', '#FFFFFF', 'mangas', '#FFFFFF', '#D50000', 6),  # Reims: Leoni
    'Metz de Vacaciones': ('#6E1D3F', '#FFFFFF', 'liso', '#6E1D3F', '#6E1D3F', 10),  # Metz: Savanier
    'Montepelado': ('#0B2265', '#F47B20', 'liso', '#0B2265', '#0B2265', 10),  # Montpellier: Benhattab
    'Estrella Reciclada': ('#00643C', '#FFFFFF', 'liso', '#FFFFFF', '#00643C', 7),  # Red Star: Durand
    'Guingampa': ('#D50000', '#111111', 'rayas', '#111111', '#D50000', 10),  # Guingamp: Hemia
    'Nancy Muñeca': ('#FFFFFF', '#D50000', 'liso', '#FFFFFF', '#FFFFFF', 10),  # Nancy: Dabasse
    'So Show': ('#FFD500', '#0B1F4D', 'liso', '#0B1F4D', '#FFD500', 10),  # Sochaux: Boubacar Fofana
    'Mostaza de Dijon': ('#C8102E', '#FFFFFF', 'liso', '#C8102E', '#C8102E', 10),  # Dijon: Barka
    'Clermont a Pie': ('#C8102E', '#0B2A6B', 'liso', '#0B2A6B', '#C8102E', 10),  # Clermont Foot: Sambia
    'Dunkerque Sin Barcos': ('#0B2265', '#FFFFFF', 'liso', '#FFFFFF', '#0B2265', 10),  # Dunkerque: Lebeau
    # Arabia
    'Al-Hilo': ('#0033A0', '#FFFFFF', 'liso', '#FFFFFF', '#0033A0', 8),  # Al-Hilal: Rúben Neves
    'Al-Siuuu': ('#FFE000', '#00247D', 'liso', '#00247D', '#FFE000', 7),  # Al-Nassr: Cristiano Ronaldo
    'Al-Adrenalina': ('#FFD100', '#111111', 'rayas', '#111111', '#111111', 10),  # Al-Ittihad: Aouar
    'Al-Alhelí': ('#FFFFFF', '#006C35', 'liso', '#FFFFFF', '#006C35', 17),  # Al-Ahli: Toney
    'Al-Casino': ('#D50000', '#FFD100', 'liso', '#D50000', '#D50000', 33),  # Al-Qadsiah: Julián Quiñones
    'Al-Diario': ('#D2BA9C', '#5A1F1F', 'liso', '#5A1F1F', '#D2BA9C', 9),  # Diriyah: Laborde
    'Al-Champú': ('#FFFFFF', '#111111', 'banda', '#FFFFFF', '#FFFFFF', 10),  # Al-Shabab: Carrasco
    'Neón': ('#1B2A9B', '#D8F000', 'liso', '#1B2A9B', '#1B2A9B', 10),  # NEOM: Benrahma
    'Al-Etiqueta': ('#006B3C', '#D50000', 'rayas', '#FFFFFF', '#006B3C', 11),  # Al-Ettifaq: Ondrej Duda
    'Al-Taburete': ('#FFD800', '#0B3D91', 'liso', '#0B3D91', '#FFD800', 18),  # Al-Taawoun: El Mahdioui
    'Al-Fatal': ('#00843D', '#0B57C9', 'liso', '#0B57C9', '#00843D', 11),  # Al-Fateh: Batna
    'Al-Colegio': ('#FFE600', '#00803C', 'liso', '#00803C', '#FFE600', 7),  # Al-Khaleej: Joshua King
    # MLS
    'Inter Mi Ami': ('#F7B5CD', '#111111', 'liso', '#111111', '#F7B5CD', 10),  # Inter Miami: Messi
    'Galaxia Lejana': ('#FFFFFF', '#00245D', 'banda', '#FFFFFF', '#FFFFFF', 18),  # LA Galaxy: Reus
    'Ángeles Caídos': ('#111111', '#C39E6D', 'liso', '#111111', '#111111', 7),  # Los Angeles FC: Son Heung-min
    'Chicago en Llamas': ('#B31B1B', '#0B1F4D', 'liso', '#0B1F4D', '#B31B1B', 9),  # Chicago Fire: Lewandowski
    'Atlanta Desunida': ('#80000A', '#111111', 'rayas', '#111111', '#111111', 10),  # Atlanta United: Almirón
    'Seattle Sin Dormir': ('#5D9741', '#005595', 'liso', '#005595', '#5D9741', 10),  # Seattle Sounders: Pedro de la Vega
    'Nueva York Cheesecake': ('#6CACE4', '#041E42', 'liso', '#041E42', '#6CACE4', 10),  # New York City FC: Maxi Moralez
    'Red Bull Sin Alas': ('#FFFFFF', '#ED1E36', 'liso', '#ED1E36', '#ED1E36', 10),  # New York Red Bulls: Forsberg
    'Orlando Mickey': ('#633492', '#FFFFFF', 'liso', '#633492', '#633492', 7),  # Orlando City: Griezmann
    'Toronto Raptado': ('#B81137', '#7A0C24', 'liso', '#B81137', '#B81137', 10),  # Toronto FC: Mihailovic
    'Vancouver Bajo Cero': ('#FFFFFF', '#00245E', 'liso', '#FFFFFF', '#FFFFFF', 13),  # Vancouver Whitecaps: Müller
    'Colón Perdido': ('#FEDD00', '#111111', 'liso', '#111111', '#FEDD00', 10),  # Columbus Crew: Brais Méndez
}

# Nombres del código original que la base editada cambió (y viceversa).
ALIAS = {'Real Madriz': 'Real Vadrid', 'Girona Sorpresa': 'Gordona', 'Athletic de Bilbao': 'Flaco de bilbao'}


# Club -> cómo se llama en el juego su figura real: es quien lleva el dorsal principal (identidad.dorsales)
FIGURAS = {
    'Nacionall de Montevideo': ('Ruben Botta Mago',),
    'Belgrano de Cordillera': ('Lucas Celofán',),
    'Juventude Jubilada': ('Alan Cardigan',),
    'Fortaleza de Naipes': ('Lucas Crispín',),
    'Ceará Sin Cera': ('Vina Vinacho',),
    'Chapecoense Verdinha': ('Yannick Bolazo',),
    'Coelho Mineiro Cansado': ('Gonzalo Mastín',),
    'Tigre Carbonizado de Criciúma': ('Rómulo Otoño',),
    'Goiás Esmeralda Falsa': ('Wellington Ratón de Biblioteca',),
    'Coxa Branca Flaca': ('Josué Sin Muros',),
    'Furacão Paranaense Apagado': ('Kevin Viverón',),
    'Padova Doctorado': ('Alejandro Papito',),
    'Frosinone Congelado': ('Romano Schmidtón',),
    'Monza Pit Stop': ('Matteo Pessinazo',),
    'Venezia Inundada': ('Albion Ramillón',),
    'Palermo Cannolo': ('Joel Pohjanpalito',),
    'Sampdoria Sin Mancini': ('Lorenzo Insignificante',),
    'Cadiz Chirigota': ('Suso Susito',),
    'Leganes Pepinero': ('Dani Rodrigazo Pepino',),
    'Valladolid Sin Fenomeno': ('Julien Ponceaudo',),
    'Malaga Boqueron': ('Larrubia La Morena',),
    'Eibar Plus': ('Jon San Juanero',),
    'Las Palma-Hand': ('Kirian Kiriko',),
    'UD Almeríaso': ('Arribas Abajo',),
    'Depor Tivo': ('Yeremay Yaeramayo',),
    'Real Racing Acelerado': ('Sergio Zapping',),
    'West Bromista': ('Mikey Johnstonazo',),
    'Norwich Canarito': ('Kenny McLeanito',),
    'Ipswich Tractorista': ('Julio Encizaña',),
    'Leicester Milagrito': ('Wout Faena',),
    'Sunderland Til-I-Get-Back': ('Granit Chacarera',),
    'Leeds Champion': ('Harry Náufrago',),
    'Sheffield United-Aires': ('Callum Aeropuerto',),
    'Burnley Express': ('Josh Culebrón',),
    'Galatasaray Kebab': ('Victor Osimhen-mascara',),
    'Celtic de Glasgow Lluvioso': ('Callum McGregor-capitan',),
    'Club Brujas': ('Hans Vanaken-capitan',),
    'Feyenoord de Rottendam': ('Luciano Valente-valiente',),
    'PSV Eindhofen': ('Ivan Perisic-veterano',),
    'Ajax de Amsterdamnada': ('Julian Brandy',),
    'Sporting Sin Gyokeres': ('Luis Suarez-el-otro',),
    'Puerto FC': ('Samu Rayo Samu',),
    'Benfica Maldito': ('Vangelis Pavo Lidia',),
    'Universitario de la U': ('Alex Valera-gol',),
    'Desindependiente': ('Santiago Montículo',),
    'San Lorenzont': ('Alexis Cuello',),
    'Gremiont': ('Martin Braithwaite Vikingo',),
    'Botaagua': ('Danilo Santurrón',),
    'Santos Dumont': ('Neymar Duro-en-fiesta',),
    'Deportivo Casi': ('Gustavo Cuellón',),
    'Junior daddy': ('Luis Murciélago',),
    'Poderoso de la Montaña Rusa': ('Juanfer Quintero Panza',),
    'Narconal': ('James Rodriguez-vidrio',),
    'Manchester Billete': ('Erling Gasoland',),
    'Arsenal Pechofrio': ('Bukayo Sacachispas',),
    'Pool de Higado': ('Virgil El Muro',),
    'City Rojo': ('Bruno Penaldes',),
    'Chelsea Guarderia': ('Cole Frío',),
    'Spurs sin Copas': ('Ángel Romeral', 'Óscar Romerillo Mago', 'Cristian Romerazo', 'Carlos Romería'),
    'Newcastle Petrodolar': ('Bruno Guimaraesquisito',),
    'Aston Villano': ('Morgan Rogelio', 'Samuel Roces'),
    'Nottingham Deforestado': ('Morgan Gibbs-Blanco',),
    'Brighton Algoritmo': ('Kaoru Mitomate',),
    'Crystal Palacete': ('Adam Cuartón', 'Adam Whartonazo'),
    'Everton Caramelo': ('Jack Grealishampu', 'Jack Gringo'),
    'Real Vadrid': ('Kylian Mbappenal', 'Ethan Mbapapilla'),
    'FC Farcelona': ('Lamine Yabien',),
    'Patetico de Madriz': ('Julian Spider',),
    'Gordona': ('Santiago Beltrompo', 'Lucas Beltranquilo', 'Fran Beltranca'),
    'Real Suciedad': ('Mikel Oyarcabezazo',),
    'Flaco de bilbao': ('Nico Billiams',),
    'Submarino Oxidado': ('Gerard Morenito',),
    'Betis Manque Pierda': ('Isco Magia Vieja',),
    'Sevilla Sin Monchi': ('Obed Vagón', 'Ruben Vargasolina'),
    'Valencia Sin Estadio': ('Jose Gaya-yai',),
    'Celta de Viejo': ('Iago Aspasiempre',),
    'Pobres Vagos': ('Leonardo Castrado',),
    'Volcánico Apagado de Pasto': ('Julián Quiñielas',),
    'Cruzeiro Endeudado': ('Matheus Peral',),
    'Boca Grande': ('Leandro Paredón Armador', 'Franco Parlantes', 'Aitor Paredon'),
    'River Au': ('Angelito Correa',),
    'Corriendo': ('Adrian Maravilla Martinez',),
    'Talleres de tallarines': ('Federico Fattori Fatiga',),
    'Pincharratas de La Plata': ('Tiago Palacios Principe',),
    'Vélez Sarsfall': ('Manuel Lanzini Lanza', 'Manu Lesionini'),
    'Rosario Canalla': ('Angel Di Maria Fideo',),
    'Lanús Granate Oxidado': ('Marcelino Moreno Morocho',),
    'Huracán Brisa': ('Óscar Romerillo Mago',),
    'Boca Amargo': ('Edinson Matador Viejito',),
    'Bayerna de Munich': ('Harry Caña',),
    'Borussia Dormund': ('Serhou Girasol',),
    'Paris Saint-Gayman': ('Moussa Dembelesa', 'Ousmane Dembelesión'),
    'Piamonte Calcio': ('Kenan Yildiz-joya',),
    'Inter de Milan Roto': ('Lautaro Martinez-toro',),
    'Milan Abuelo': ('Christian Pulisic-USA',),
    'Napoli Pizzeria': ('Scott McTomahawk',),
    'Roma Imperio Caido': ('Paulo Dybalazo',),
    'Lazio Aguila Calva': ('Mattia Zaccagnino',),
    'Atalanta Diosa Cansada': ('Charles De Ketchupere',),
    'Fiorentina Violeta Marchita': ('Pedro Gonzalvez Pote',),
    'Bologna Mortadela': ('Riccardo Orsolinazo',),
    'Como Lago Rico': ('Nico Paz-y-Amor',),
    'Torino Granate Triste': ('Nikola Vlasicazo',),
    'Genoa Pesto': ('Morten Frendrupazo',),
    'Godoy Cruz y Raya': ('Martín Pinocho',),
    'Torito de Mataderos': ('Alejo Gonzalón',),
    'Deportivo Morrón': ('Elías Contrataque',),
    'Danubio Seco': ('Thaiel Peraltica',),
    'Liverpul Uruguayo': ('Lautaro Laucha Acosta',),
    'Racing Sin Frenos': ('Enzo Dolares', 'Toto Fernanduki', 'Santiago Fernandelas', 'Damián Fernandote'),
    'River Platita': ('Fausto Veranillo', 'Federico Fedelito Vera'),
    'Tacuarembomba': ('Nico Gonzalitro', 'Giovanni Gonzaleta', 'Leandro Gonzalez Pirex', 'Izan Gonzalón'),
    'Rentistas Sin Renta': ('Jose Sosa Principito', 'Borna Sosaso', 'Santiago Sosa Pulmon', 'Ramon Sosa Vendido'),
    'Sud America del Norte': ('Milton Gimenez', 'Matias Gimenez Roto', 'Josema Lesiones', 'Enzo Gimenez Gemelo'),
    'El Nacional Importado': ('Borja Iglesiapanda', 'Miguel Borjita Colibri'),
    'Mushuc Ruina': ('Juan José Menea',),
    'Leipzig Te Da Alas': ('Willi Órbita',),
    'Bayer Neverkusen': ('Timothy Timbre', 'Malik Timbal'),
    'Stuttgarra': ('Deniz Untado',),
    'Salchicha de Frankfurt': ('Jonathan Burrito',),
    'Mönchen-Trabalenguas': ('Tim Clandestino',),
    'Hamburguesa SV': ('Fábio Vieira-al-ajillo',),
    'Músicos de Bremen': ('Jens Estadio',),
    'Colonia Perfume': ('Saïd El Maleta',),
    'Unión Sin Muro': ('Rani Cadera',),
    'Schalke Cero Puntos': ('Edin Dzekolosal',),
    'Lobos de Wolfsburgo': ('Maximilian Arnés',),
    'Berlina Rellena': ('Josip Bricolaje', 'David Brécol'),
    'Sankt Pirata': ('Branimir Gota',),
    'Hannover 69': ('Marcel Hartazgo',),
    'Kaiser Chucrut': ('Marlon Ritmo',),
    'Nuremberguer': ('Julian Justiciero',),
    'Bochumbia': ('Jarne Estofado',),
    'Heidi-nheim': ('Patrick Manteca',),
    'Holstein Quién': ('Jonas Termostato',),
    'Dinamo Dresdentista': ('Jakob Lémur',),
    'Karlsruido': ('Marvin Vainilla',),
    'Olympique Marsellesa': ('Pierre-Emile Hoy-viernes',),
    'Olympique Leonés': ('Corentin Tolito',),
    'Mónaco Casino': ('Zakaria Aboukhlalito', 'Zakaria Fideos', 'Zakaria Hojalata', 'Zakaria Taxi'),
    'Lila': ('Andre Manosflojas', 'Andre Almeidita', 'André Franqueza', 'André Gomazo'),
    'Lens de Contacto': ('Florian Tobogán',),
    'Los Renos': ('Blas Riveros', 'Ludovic Bla-bla'),
    'Nice Try': ('Ousmane Dioptría', 'Edan Diodo', 'Sofiane Diez', 'Pape Tiempo Diop'),
    'Estrasbús': ('Joaquín Panecillo',),
    'Too Loose': ('Aron Dónut',),
    'El Otro París': ('Ilan Kebab',),
    'Brestido': ('Ludovic Ajo-arriero',),
    'San Esteban': ('Zuriko David-chivito',),
    'Nantes y Después': ('Johann Le-penas',),
    'Champaña de Reims': ('Giovanni Leónidas', 'Théo Leoncito'),
    'Metz de Vacaciones': ('Téji Sabañón',),
    'Montepelado': ('Yassine Ben-atado',),
    'Estrella Reciclada': ('Damien Durazno',),
    'Guingampa': ('Amine Amnesia',),
    'Nancy Muñeca': ('Adrian De-base',),
    'So Show': ('Boubacar Fonética',),
    'Mostaza de Dijon': ('Yanis Barca',),
    'Clermont a Pie': ('Junior Sandía',),
    'Dunkerque Sin Barcos': ('Adrien Lebrel',),
    'Al-Hilo': ('Rúben Nieves',),
    'Al-Siuuu': ('Cristiano Siuuunaldo',),
    'Al-Adrenalina': ('Houssem Ahorro',),
    'Al-Alhelí': ('Ivan Tonelada',),
    'Al-Casino': ('Julián Quiñielas',),
    'Al-Diario': ('Gaëtan La-borde',),
    'Al-Champú': ('Yannick Carrasposo',),
    'Neón': ('Saïd Benrama',),
    'Al-Etiqueta': ('Ondrej Dudoso',),
    'Al-Taburete': ('Aschraf El Mediodía',),
    'Al-Fatal': ('Mourad Batata',),
    'Al-Colegio': ('Joshua Kiosco',),
    'Inter Mi Ami': ('Rayane Mesa', 'Lionel Pecsi'),
    'Galaxia Lejana': ('Marco Reúma',),
    'Ángeles Caídos': ('Heung-min Hijo',),
    'Chicago en Llamas': ('Robert Abueloski',),
    'Atlanta Desunida': ('Miguel Almidón',),
    'Seattle Sin Dormir': ('Pedro De la Siesta',),
    'Nueva York Cheesecake': ('Maxi Moralina',),
    'Red Bull Sin Alas': ('Emil Fósforo',),
    'Orlando Mickey': ('Antoine Hombregris',),
    'Toronto Raptado': ('Djordje Miau-lovic',),
    'Vancouver Bajo Cero': ('Friedrich Muelle', 'Thomas Muletilla', 'Kevin Muletas'),
    'Colón Perdido': ('Brais Magia',),
}
