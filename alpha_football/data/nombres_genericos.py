# -*- coding: utf-8 -*-
"""
Alpha Football v0.4.22.0 — NOMBRES Y APELLIDOS GENÉRICOS (no parodias) por país.

Los usan los regens (retiros.py), los canteranos, los agentes libres y los jugadores nuevos del
editor para que cada nacionalidad tenga nombres propios y la combinación nombre + apellido casi
nunca se repita. Hay 12 países (los de paises.PAISES) con 100 o más nombres y 100 o más apellidos cada uno.
`retiros.NOMBRES_POR_PAIS` es este mismo diccionario.
"""
from __future__ import annotations


def _lista(texto: str) -> list:
    """'Juan, Pedro' -> ['Juan', 'Pedro'] (separa por comas y por saltos de línea)."""
    return [x.strip() for x in texto.replace("\n", " ").split(",") if x.strip()]


_COLOMBIA_N = _lista("""
Juan, Andrés, Carlos, Santiago, Sebastián, Camilo, Felipe, Jhon, Luis, Daniel,
Kevin, Brayan, Juan David, Jhonatan, Mateo, Samuel, Cristian, Óscar, Duván, Yeison,
Alejandro, Alexander, Álvaro, Anderson, Andrey, Ángel, Antony, Armando, Bladimir, Brandon,
Breiner, César, Cristopher, Dairon, Damián, Darwin, David, Dayro, Deiver, Deyber,
Diego, Diomedes, Edgar, Edwin, Eduardo, Efraín, Elkin, Emerson, Emilio, Erick,
Esteban, Fabián, Fabio, Faustino, Fernando, Francisco, Frank, Freddy, Gabriel, Germán,
Gilberto, Giovanni, Gustavo, Hader, Harold, Héctor, Hernán, Hugo, Iván, Jaime,
Jair, Jairo, James, Javier, Jefferson, Jeison, Jerson, Jesús, Jhoan, Jhon Jairo,
Jorge, José, Josué, Juan Camilo, Juan Carlos, Juan Pablo, Julián, Kleber, Leonardo, Lorenzo,
Manuel, Marcos, Mario, Mauricio, Miguel, Nelson, Néstor, Nicolás, Orlando, Pablo,
Rafael, Ramiro, Raúl, Ricardo, Roberto, Rodrigo, Rubén, Sergio, Stiven, Tomás,
Wilmar, Wílder, William, Yerry, Yimmi
""")
_COLOMBIA_A = _lista("""
Rodríguez, Gómez, Martínez, Hernández, López, García, Moreno, Mosquera, Ramírez, Valencia,
Palacios, Castaño, Rentería, Cuesta, Arboleda, Quiñones, Murillo, Zapata, Ospina, Cardona,
Restrepo, Giraldo, Bedoya, Cuadrado, Acosta, Aguirre, Alzate, Angulo, Arango, Arias,
Ayala, Barrios, Blandón, Bolaños, Borja, Bravo, Cabrera, Caicedo, Calderón, Campaz,
Cano, Carvajal, Castillo, Castro, Chará, Córdoba, Correa, Cortés, Díaz, Duque,
Escobar, Espinosa, Fernández, Figueroa, Flórez, Franco, Gaviria, González, Gutiérrez, Guzmán,
Henao, Herrera, Hurtado, Jaramillo, Lasso, Londoño, Lozano, Marín, Mejía, Mena,
Montoya, Mora, Muñoz, Naranjo, Obando, Ocampo, Orozco, Ortiz, Osorio, Pabón,
Parra, Patiño, Peña, Perea, Pérez, Pineda, Posada, Quintero, Ríos, Rivera,
Rojas, Romero, Rueda, Salazar, Sánchez, Sarmiento, Sierra, Suárez, Tapia, Tobón,
Torres, Trujillo, Uribe, Valderrama, Vargas, Vásquez, Vélez, Villa, Zambrano
""")

_BRASIL_N = _lista("""
João, Pedro, Lucas, Gabriel, Matheus, Rafael, Gustavo, Felipe, Vinícius, Thiago,
Bruno, Caio, Rodrigo, Diego, Igor, Luan, Wesley, Kaique, Davi, Everton,
Adriano, Alan, Alex, Alisson, Anderson, André, Arthur, Augusto, Bernardo, Breno,
Carlos, Cauã, Cássio, César, Cláudio, Cristiano, Danilo, Douglas, Eduardo, Elias,
Emerson, Enzo, Erick, Fábio, Fabrício, Fernando, Fred, Gerson, Guilherme, Heitor,
Henrique, Hugo, Humberto, Iago, Ítalo, Jean, Jonas, Jorge, José, Júlio,
Kauê, Leandro, Leonardo, Léo, Lorenzo, Luiz, Marcelo, Marcos, Mário, Mateus,
Maurício, Miguel, Murilo, Nathan, Nelson, Otávio, Paulo, Patrick, Renan, Renato,
Ricardo, Roberto, Rogério, Samuel, Sérgio, Thales, Tiago, Vítor, Wagner, Walter,
Willian, Yuri, Ygor, Wellington, Washington, Raphael, Otto, Nicolas, Natan, Marlon,
Luciano, Lázaro, Kleber, Jefferson, Hélio, Gilberto, Giovani, Diogo, Denílson, Daniel,
Cleiton, Caetano
""")
_BRASIL_A = _lista("""
Silva, Santos, Oliveira, Souza, Lima, Pereira, Costa, Ferreira, Almeida, Carvalho,
Ribeiro, Gomes, Martins, Rocha, Barbosa, Araújo, Nascimento, Moura, Cardoso, Teixeira,
Correia, Dias, Alves, Andrade, Assis, Azevedo, Batista, Bezerra, Borges, Braga,
Brito, Campos, Cavalcante, Coelho, Conceição, Cunha, Duarte, Fernandes, Figueiredo, Fonseca,
Freitas, Garcia, Guimarães, Henrique, Lacerda, Leite, Lopes, Macedo, Machado, Magalhães,
Marques, Medeiros, Melo, Mendes, Miranda, Monteiro, Moraes, Moreira, Nogueira, Nunes,
Paiva, Peixoto, Pinto, Ramos, Reis, Rezende, Rodrigues, Sampaio, Sá, Siqueira,
Tavares, Vasconcelos, Vieira, Xavier, Amaral, Aguiar, Barros, Bastos, Bittencourt, Cordeiro,
Domingues, Esteves, Farias, Franco, Gonçalves, Lemos, Maia, Matos, Neves, Pacheco,
Prado, Queiroz, Ribas, Salgado, Santana, Soares, Toledo, Viana, Barreto, Cabral,
Camargo, Carneiro, Castro, Dantas, Fagundes, Galvão, Holanda, Jesus, Lobo, Mattos, Nobre
""")

_ARGENTINA_N = _lista("""
Juan, Matías, Lautaro, Nicolás, Facundo, Santiago, Tomás, Agustín, Franco, Gonzalo,
Ezequiel, Julián, Thiago, Valentín, Leandro, Maximiliano, Joaquín, Bruno, Lucas, Enzo,
Alan, Alejandro, Alexis, Ariel, Axel, Baltasar, Bautista, Benjamín, Braian, Brian,
Cristian, Damián, Dante, Diego, Eduardo, Emanuel, Emiliano, Ernesto, Esteban, Fabián,
Federico, Fernando, Gabriel, Germán, Gastón, Guido, Guillermo, Gustavo, Héctor, Hernán,
Ignacio, Iván, Jeremías, Jorge, José, Juan Cruz, Juan Manuel, Kevin, Lisandro, Luciano,
Luis, Manuel, Marcelo, Marcos, Mariano, Mario, Martín, Mateo, Mauro, Miguel,
Nahuel, Néstor, Octavio, Pablo, Patricio, Pedro, Rafael, Ramiro, Raúl, Renzo,
Ricardo, Rodrigo, Rubén, Sebastián, Sergio, Simón, Tadeo, Teo, Walter, Yamil,
Marco, Lorenzo, Dylan, Jonathan, Cristóbal, Elías, Horacio, Claudio, Carlos, Aníbal
""")
_ARGENTINA_A = _lista("""
González, Fernández, Rodríguez, López, Martínez, Pérez, Gómez, Díaz, Romero, Sosa,
Álvarez, Benítez, Acosta, Medina, Herrera, Suárez, Aguirre, Giménez, Ledesma, Paredes,
Molina, Correa, Aguilar, Alonso, Arce, Ávalos, Bustos, Cabrera, Cáceres, Campos,
Carrizo, Castillo, Castro, Cardozo, Chávez, Contreras, Cruz, Delgado, Domínguez, Duarte,
Escobar, Farías, Figueroa, Flores, Franco, Funes, Gallardo, García, Godoy, Guzmán,
Gutiérrez, Ibáñez, Juárez, Luna, Maldonado, Mansilla, Márquez, Mendoza, Miranda, Montenegro,
Morales, Moreno, Muñoz, Navarro, Núñez, Ojeda, Olivera, Ortiz, Palacios, Peralta,
Pereyra, Quiroga, Ramírez, Reyes, Ríos, Rivero, Rojas, Rossi, Ruiz, Salas,
Sánchez, Silva, Soria, Toledo, Torres, Vargas, Vega, Vera, Villalba, Villarreal,
Zárate, Barrios, Bravo, Coronel, Dávila, Esquivel, Ferreyra, Gaitán, Heredia, Lucero,
Maidana, Montiel, Pizarro, Robles, Sandoval, Tapia, Urquiza, Vázquez, Videla, Zabala
""")

_ESPANA_N = _lista("""
Pablo, Álvaro, Sergio, Javier, Adrián, Hugo, Marcos, Iker, Unai, Raúl,
Alejandro, Daniel, Mario, Rubén, Iván, Aitor, Jorge, Manuel, Gonzalo, Nacho,
Aarón, Abel, Adolfo, Alberto, Alfonso, Andrés, Ángel, Antonio, Arnau, Asier,
Borja, Carlos, César, Cristian, Dani, David, Diego, Eduardo, Enrique, Eric,
Ernesto, Fernando, Francisco, Gabriel, Gerard, Guillermo, Héctor, Ibai, Ignacio, Imanol,
Isaac, Joan, Joaquín, Jon, Jordi, José, Josep, Juan, Julen, Lucas,
Luis, Marc, Martín, Mateo, Miguel, Mikel, Nil, Óscar, Oriol, Pau,
Pedro, Rafael, Ramón, Roberto, Rodrigo, Samuel, Santiago, Saúl, Sebastián, Tomás,
Víctor, Xavier, Yeray, Aleix, Aimar, Beñat, Gaizka, Iñaki, Lander, Pelayo,
Rober, Salvador, Teo, Bruno, Ander, Fran, Joel, Kike, Lluís, Marcel, Nico, Odei
""")
_ESPANA_A = _lista("""
García, Fernández, González, Rodríguez, López, Martínez, Sánchez, Pérez, Gómez, Martín,
Jiménez, Ruiz, Hernández, Díaz, Moreno, Muñoz, Álvarez, Romero, Navarro, Torres,
Domínguez, Vázquez, Gil, Serrano, Blanco, Molina, Morales, Suárez, Ortega, Delgado,
Castro, Ortiz, Rubio, Marín, Sanz, Iglesias, Medina, Garrido, Cortés, Castillo,
Santos, Lozano, Guerrero, Cano, Prieto, Méndez, Cruz, Calvo, Gallego, Vidal,
León, Márquez, Herrera, Peña, Flores, Cabrera, Campos, Vega, Fuentes, Carrasco,
Diez, Caballero, Reyes, Nieto, Aguilar, Pascual, Santana, Herrero, Montero, Lorenzo,
Hidalgo, Giménez, Ibáñez, Ferrer, Durán, Santiago, Benítez, Mora, Vicente, Vargas,
Arias, Carmona, Crespo, Román, Pastor, Soto, Sáez, Velasco, Moya, Soler,
Parra, Esteban, Bravo, Gallardo, Rojas, Aguirre, Etxeberria, Goikoetxea, Urrutia, Mendizábal,
Aranda, Casado, Bermúdez, Villanueva, Segura, Salas, Palacios, Roldán, Cordero, Redondo
""")

_INGLATERRA_N = _lista("""
Jack, Harry, Oliver, George, James, Charlie, Thomas, Jacob, Alfie, Oscar,
William, Joshua, Ethan, Callum, Mason, Lewis, Ryan, Connor, Jordan, Tyler,
Aaron, Adam, Alex, Alexander, Andrew, Archie, Arthur, Ben, Benjamin, Blake,
Bradley, Brandon, Cameron, Carl, Cole, Daniel, Danny, David, Dean, Declan,
Dominic, Edward, Elliot, Finley, Frankie, Freddie, Gareth, Gary, Harrison, Henry,
Isaac, Jake, Jamie, Jason, Jay, Jesse, Joe, Joel, Jonathan, Jude,
Kai, Kieran, Kyle, Leo, Liam, Logan, Louis, Luke, Marcus, Mark,
Matthew, Max, Michael, Nathan, Nicholas, Noah, Owen, Patrick, Paul, Peter,
Phil, Reece, Reuben, Rhys, Richard, Robert, Ronnie, Rory, Sam, Samuel,
Scott, Sean, Sebastian, Stanley, Stephen, Theo, Tom, Toby, Tommy, Troy,
Vincent, Wayne, Zach, Ashley, Craig, Dylan, Elijah, Jayden, Kevin, Lloyd
""")
_INGLATERRA_A = _lista("""
Smith, Jones, Taylor, Brown, Williams, Wilson, Johnson, Davies, Robinson, Wright,
Thompson, Evans, Walker, White, Roberts, Green, Hall, Wood, Jackson, Clarke,
Harris, Lewis, Allen, Anderson, Armstrong, Baker, Barnes, Bell, Bennett, Brooks,
Bailey, Butler, Campbell, Carter, Chapman, Clark, Cole, Collins, Cook, Cooper,
Cox, Cross, Dixon, Edwards, Ellis, Fisher, Fletcher, Foster, Fox, Gibson,
Gray, Griffiths, Hamilton, Harrison, Hart, Hayes, Henderson, Hill, Holmes, Howard,
Hudson, Hughes, Hunt, Hunter, James, Kelly, Kennedy, King, Knight, Lawrence,
Lee, Marshall, Martin, Mason, Matthews, Miller, Mills, Mitchell, Moore, Morgan,
Morris, Murray, Nelson, Newman, Owen, Palmer, Parker, Patel, Payne, Pearce,
Phillips, Powell, Price, Reed, Reynolds, Richardson, Rogers, Russell, Saunders, Scott,
Shaw, Simpson, Spencer, Stevens, Stewart, Turner, Walsh, Ward, Watson, Webb
""")

_ITALIA_N = _lista("""
Alessandro, Andrea, Antonio, Alberto, Aldo, Alessio, Angelo, Antonino, Armando, Bruno,
Carlo, Christian, Claudio, Cristiano, Daniele, Davide, Dario, Diego, Domenico, Edoardo,
Emanuele, Enrico, Enzo, Fabio, Fabrizio, Federico, Filippo, Flavio, Francesco, Franco,
Gabriele, Gaetano, Gianluca, Gianmarco, Giacomo, Giorgio, Giovanni, Giulio, Giuseppe, Giancarlo,
Guido, Ivan, Jacopo, Leonardo, Lorenzo, Luca, Luciano, Luigi, Manuel, Marco,
Mario, Marino, Massimo, Matteo, Mattia, Maurizio, Michele, Nicola, Nicolò, Orlando,
Pasquale, Paolo, Pietro, Raffaele, Riccardo, Roberto, Rocco, Rosario, Salvatore, Samuele,
Sandro, Sergio, Simone, Stefano, Tommaso, Umberto, Valerio, Vincenzo, Vito, Vittorio,
Walter, Zeno, Elia, Emilio, Ettore, Fausto, Fedele, Gennaro, Ignazio, Italo,
Livio, Lucio, Mirko, Ottavio, Renato, Romeo, Ruggero, Santo, Sebastiano, Tiziano,
Ugo, Alfredo, Amedeo, Bernardo, Cesare, Dino, Eros, Ennio, Fulvio
""")
_ITALIA_A = _lista("""
Rossi, Russo, Ferrari, Esposito, Bianchi, Romano, Colombo, Ricci, Marino, Greco,
Bruno, Gallo, Conti, De Luca, Mancini, Costa, Giordano, Rizzo, Lombardi, Moretti,
Barbieri, Fontana, Santoro, Mariani, Rinaldi, Caruso, Ferrara, Galli, Martini, Leone,
Longo, Gentile, Martinelli, Vitale, Lombardo, Serra, Coppola, De Santis, D'Angelo, Marchetti,
Parisi, Villa, Conte, Ferraro, Ferri, Fabbri, Bianco, Marini, Grasso, Valentini,
Messina, Sala, De Angelis, Gatti, Pellegrini, Palumbo, Sanna, Farina, Rizzi, Monti,
Cattaneo, Morelli, Amato, Silvestri, Mazza, Testa, Grassi, Pellegrino, Carbone, Giuliani,
Benedetti, Barone, Rossetti, Caputo, Montanari, Guerra, Palmieri, Bernardi, Martino, Fiore,
De Rosa, Ferretti, Bellini, Basile, Riva, Donati, Piras, Vitali, Battaglia, Sartori,
Neri, Costantini, Milani, Pagano, Ruggiero, Sorrentino, D'Amico, Orlando, Negri, Bassi, Cirillo
""")

_URUGUAY_N = _lista("""
Alejandro, Álvaro, Andrés, Agustín, Alan, Alexis, Ángel, Antonio, Ariel, Bruno,
Brian, Carlos, Cristian, Damián, Daniel, Darío, Diego, Eduardo, Emiliano, Emilio,
Ernesto, Ezequiel, Fabián, Facundo, Federico, Felipe, Fernando, Franco, Gabriel, Gastón,
Gerardo, Germán, Gonzalo, Guillermo, Gustavo, Hugo, Ignacio, Ismael, Jonathan, Jorge,
José, Juan, Julio, Lautaro, Leandro, Leonardo, Lucas, Luciano, Luis, Marcelo,
Marcos, Mario, Martín, Mathías, Mauricio, Maximiliano, Nicolás, Octavio, Pablo, Pedro,
Rafael, Ramiro, Raúl, Renzo, Ricardo, Rodrigo, Rubén, Sebastián, Santiago, Sergio,
Tabaré, Thiago, Valentín, Walter, Washington, Yonathan, Nelson, Néstor, Matías, Mateo,
Joaquín, Jeremías, Horacio, Hernán, Gianni, Fabricio, Enzo, Elías, Dante, Cristhian,
César, Bautista, Baltasar, Axel, Aníbal, Alfonso, Adrián, Abel, Lorenzo, Maicol, Nahuel
""")
_URUGUAY_A = _lista("""
Rodríguez, González, Fernández, Pérez, Silva, García, Martínez, López, Díaz, Sosa,
Techera, Cabrera, Acosta, Suárez, Núñez, Ferreira, Pereira, Álvarez, Rivero, Rocha,
Olivera, Correa, Machado, Medina, Torres, Gómez, Cardozo, Píriz, Viera, Barrios,
Benítez, Castro, Ramos, Sánchez, Romero, Moreira, Vázquez, Duarte, Méndez, Mora,
Morales, Pintos, Lemos, Gutiérrez, Ortiz, Ríos, Rey, Vega, Giménez, Alonso,
Cáceres, Brun, Varela, Hernández, Peralta, Aguirre, Echeverría, Ferrari, Bueno, Amaral,
Bosch, Cuello, Delgado, Estévez, Fagúndez, Figueroa, Larrosa, Maciel, Maidana, Mendoza,
Nieves, Pedrozo, Quintana, Rebollo, Santos, Sena, Soca, Sorondo, Tejera, Umpiérrez,
Urruty, Vidal, Zabala, Zunino, Berrutti, Burgos, Carballo, Curbelo, Dos Santos, Falcón,
Gadea, Irigoyen, Nogueira, Pagani, Rama, Repetto, Saravia, Vilariño, Aparicio, Bagnasco
""")

_ECUADOR_N = _lista("""
Alexander, Alex, Ángel, Antonio, Anthony, Bryan, Byron, Carlos, Cristian, Cristhian,
Damián, Darwin, David, Diego, Edison, Edwin, Eduardo, Enner, Erick, Fabricio,
Fernando, Fidel, Franklin, Gabriel, Geovanny, Gonzalo, Gustavo, Henry, Hernán, Holger,
Iván, Jaime, Javier, Jefferson, Jhon, Jhonny, Joel, Jonathan, Jorge, José,
Juan, Júnior, Kevin, Kléber, Leonardo, Luis, Marcos, Mario, Michael, Miguel,
Moisés, Nelson, Nicolás, Óscar, Pablo, Patricio, Pedro, Pervis, Renato, Ricardo,
Richard, Roberto, Rodrigo, Segundo, Sebastián, Stalin, Vinicio, Washington, Wellington, Wilmer,
Wilson, Xavier, Yaimar, Alan, Andrés, Antony, Arturo, Bolívar, César, Christian,
Dixon, Elvis, Ezequiel, Félix, Galo, Gilson, Hugo, Ismael, Jairo, Joao,
Kenny, Lenín, Marlon, Milton, Narciso, Orlando, Rafael, Rolando, Walter, Willian
""")
_ECUADOR_A = _lista("""
Mina, Caicedo, Valencia, Estupiñán, Ibarra, Preciado, Plata, Hincapié, Gruezo, Arboleda,
Ayoví, Cifuentes, Cortez, Mena, Castillo, Rodríguez, Cevallos, Intriago, Lastra, Mosquera,
Quiñónez, Ordóñez, Palacios, Chalá, Bolaños, Campos, Carabalí, Caviedes, Cabezas, Cuero,
Chávez, Delgado, Espinoza, Estrada, Franco, García, Garcés, González, Guerrero, Guevara,
Herrera, Jácome, Landázuri, León, Loor, López, Lozano, Macías, Mendoza, Montaño,
Morales, Moreira, Muñoz, Navarrete, Obregón, Ortiz, Pacheco, Paredes, Paz, Pérez,
Pinargote, Quintero, Ramírez, Reasco, Reyes, Ríos, Rivera, Rojas, Romero, Ruiz,
Salazar, Sánchez, Sarmiento, Segura, Solórzano, Suárez, Tello, Terán, Tigrero, Torres,
Vargas, Vélez, Villacís, Villamar, Yagual, Zambrano, Zúñiga, Aguirre, Albán, Almeida,
Andrade, Bravo, Calero, Cedeño, Cobo, Cruz, Dávila, Egas, Flores, Gallegos, Gómez, Játiva
""")


_ALEMANIA_N = _lista("""
Lukas, Finn, Jonas, Leon, Paul, Elias, Noah, Ben, Luis, Felix, Maximilian, Moritz, Niklas, Tim, Jan, Florian,
Julian, Tobias, Fabian, Simon, David, Daniel, Philipp, Sebastian, Dominik, Marcel, Kevin, Patrick, Dennis,
Stefan, Michael, Thomas, Andreas, Christian, Markus, Matthias, Johannes, Alexander, Benjamin, Jakob, Anton,
Emil, Oskar, Karl, Theo, Henry, Mats, Ole, Till, Bastian, Carsten, Dirk, Frank, Gerd, Holger, Jens, Klaus,
Lars, Manfred, Nils, Olaf, Peter, Ralf, Sven, Torsten, Uwe, Volker, Werner, Armin, Bernd, Björn, Clemens,
Detlef, Eckhard, Fritz, Günter, Hannes, Heiko, Ingo, Joachim, Jörg, Konstantin, Leopold, Lorenz, Marius,
Mika, Nico, Pascal, Robin, Rolf, Rüdiger, Steffen, Tom, Valentin, Vincent, Wolfgang, Yannick, Jannik, Kai,
Lennart, Malte, Arne, Hendrik, Timo, Marvin, Sascha
""")
_ALEMANIA_A = _lista("""
Müller, Schmidt, Schneider, Fischer, Weber, Meyer, Wagner, Becker, Schulz, Hoffmann, Schäfer, Koch, Bauer,
Richter, Klein, Wolf, Schröder, Neumann, Schwarz, Zimmermann, Braun, Krüger, Hofmann, Hartmann, Lange,
Schmitt, Werner, Krause, Meier, Lehmann, Schmid, Schulze, Maier, Köhler, Herrmann, König, Walter, Mayer,
Huber, Kaiser, Fuchs, Peters, Lang, Scholz, Möller, Weiß, Jung, Hahn, Schubert, Vogel, Friedrich, Keller,
Günther, Frank, Berger, Winkler, Roth, Beck, Lorenz, Baumann, Franke, Albrecht, Schuster, Simon, Ludwig,
Böhm, Winter, Kraus, Martin, Schumacher, Krämer, Vogt, Stein, Jäger, Otto, Sommer, Groß, Seidel, Heinrich,
Brandt, Haas, Schreiber, Graf, Dietrich, Ziegler, Kuhn, Kühn, Pohl, Engel, Horn, Busch, Bergmann, Thomas,
Voigt, Sauer, Arnold, Wolff, Pfeiffer, Ebert, Kessler, Brenner, Eichhorn
""")
_FRANCIA_N = _lista("""
Lucas, Hugo, Louis, Gabriel, Raphaël, Arthur, Jules, Adam, Léo, Nathan, Théo, Enzo, Mathis, Tom, Maxime,
Antoine, Paul, Clément, Alexandre, Romain, Julien, Nicolas, Thomas, Quentin, Florian, Kévin, Jérémy, Mickaël,
Sébastien, Guillaume, Vincent, Benjamin, Valentin, Baptiste, Victor, Martin, Simon, Pierre, François,
Philippe, Laurent, Olivier, Frédéric, Stéphane, Christophe, Damien, Fabien, Yann, Loïc, Cédric, Mathieu,
Adrien, Aurélien, Bastien, Corentin, Dylan, Erwan, Gaël, Gaëtan, Grégoire, Killian, Lilian, Loris, Matthieu,
Maxence, Morgan, Rémi, Robin, Tanguy, Tristan, Ulysse, William, Yanis, Ibrahim, Moussa, Mamadou, Sofiane,
Karim, Malik, Rayan, Noah, Sacha, Timothée, Augustin, Côme, Gaspard, Marius, Oscar, Charles, Edouard,
Henri, Félix, Achille, Basile, Célestin, Eliott, Ferdinand, Gustave, Honoré, Hector
""")
_FRANCIA_A = _lista("""
Martin, Bernard, Dubois, Thomas, Robert, Richard, Petit, Durand, Leroy, Moreau, Simon, Laurent, Lefebvre,
Michel, Garcia, David, Bertrand, Roux, Vincent, Fournier, Morel, Girard, André, Lefèvre, Mercier, Dupont,
Lambert, Bonnet, François, Martinez, Legrand, Garnier, Faure, Rousseau, Blanc, Guérin, Muller, Henry,
Roussel, Nicolas, Perrin, Morin, Mathieu, Clément, Gauthier, Dumont, Lopez, Fontaine, Chevalier, Robin,
Masson, Sanchez, Gérard, Nguyen, Boyer, Denis, Lemaire, Duval, Joly, Gautier, Roger, Roche, Roy, Noël,
Meyer, Lucas, Meunier, Jean, Perez, Marchand, Dufour, Blanchard, Marie, Barbier, Brun, Dumas, Brunet,
Schmitt, Leroux, Colin, Fernandez, Pierre, Renard, Arnaud, Rolland, Caron, Aubert, Giraud, Leclerc, Vidal,
Bourgeois, Renaud, Lemoine, Picard, Gaillard, Philippe, Leclercq, Lacroix, Fabre, Dupuis
""")
_ARABIA_N = _lista("""
Abdullah, Mohammed, Ahmed, Khalid, Fahad, Faisal, Saud, Salem, Sultan, Nawaf, Turki, Yasser, Nasser, Majed,
Saad, Hamad, Ali, Hassan, Hussain, Ibrahim, Yahya, Abdulaziz, Abdulrahman, Abdulelah, Abdulmalik, Bandar,
Badr, Mansour, Mishal, Meshari, Rayan, Ziyad, Osama, Omar, Othman, Talal, Waleed, Sami, Samir, Adel, Anas,
Bader, Basil, Daifallah, Essa, Fawaz, Ghanim, Haitham, Hamdan, Hazim, Hisham, Ismail, Jaber, Jalal, Jamal,
Jawad, Kamel, Kareem, Mahdi, Mahmoud, Marwan, Mazen, Moataz, Muath, Mubarak, Muhannad, Murad, Musab,
Mustafa, Nabil, Nader, Naif, Qasim, Raed, Rakan, Ramzi, Rashed, Riyadh, Saeed, Saleh, Salman, Sattam,
Sharaf, Suhail, Tariq, Thamer, Waseem, Yazeed, Younes, Yousef, Zaid, Zakaria, Ayman, Akram, Amjad, Asim,
Awad, Hatim, Malik, Munir, Rami
""")
_ARABIA_A = _lista("""
Al Harbi, Al Otaibi, Al Qahtani, Al Ghamdi, Al Zahrani, Al Shehri, Al Dossari, Al Mutairi, Al Shammari,
Al Enezi, Al Subaie, Al Yami, Al Malki, Al Juhani, Al Balawi, Al Amri, Al Asmari, Al Shahrani, Al Bishi,
Al Sulami, Al Thaqafi, Al Rashidi, Al Hazmi, Al Faraj, Al Khaibari, Al Najjar, Al Sahli, Al Hamdan,
Al Ahmari, Al Anazi, Al Bakr, Al Bulayhi, Al Burayk, Al Dhafiri, Al Fadhel, Al Fraidi, Al Ghannam,
Al Habib, Al Hajri, Al Halafi, Al Hammami, Al Hassan, Al Jadani, Al Jahdali, Al Jowhar, Al Kassar,
Al Khaldi, Al Khateeb, Al Khulaif, Al Kuwaykibi, Al Lajami, Al Mahyani, Al Majhad, Al Mansour, Al Marri,
Al Masri, Al Mazroui, Al Muwallad, Al Nabit, Al Nakhli, Al Nemer, Al Obaid, Al Omran, Al Owais, Al Qarni,
Al Qasim, Al Qunaibet, Al Rabiei, Al Ruwaili, Al Saadi, Al Saeed, Al Safri, Al Sagoor, Al Saiari, Al Salem, Al Sanbi,
Al Sayari, Al Sharari, Al Shahri, Al Shamrani, Al Sharif, Al Shanqeeti, Al Sumayhan, Al Tambakti,
Al Tayyar, Al Wakid, Al Zaidi, Al Zubaidi, Asiri, Bahebri, Bamasud, Barnawi, Hawsawi, Kadesh, Kanno,
Khabrani, Madkhali, Majrashi, Masrahi, Sharahili
""")
_EEUU_N = _lista("""
James, John, Robert, Michael, William, David, Joseph, Thomas, Charles, Christopher, Daniel, Matthew,
Anthony, Mark, Steven, Andrew, Joshua, Kenneth, Kevin, Brian, George, Timothy, Ronald, Jason, Edward,
Jeffrey, Ryan, Jacob, Gary, Nicholas, Eric, Jonathan, Stephen, Larry, Justin, Scott, Brandon, Benjamin,
Samuel, Gregory, Alexander, Patrick, Frank, Raymond, Jack, Dennis, Jerry, Tyler, Aaron, Jose, Adam,
Nathan, Henry, Zachary, Douglas, Peter, Kyle, Noah, Ethan, Jeremy, Walter, Christian, Keith, Roger,
Terry, Austin, Sean, Gerald, Carl, Dylan, Harold, Jordan, Jesse, Bryan, Lawrence, Arthur, Gabriel,
Bruce, Logan, Billy, Albert, Willie, Alan, Juan, Wayne, Roy, Ralph, Randy, Eugene, Vincent, Russell,
Elijah, Louis, Bobby, Philip, Johnny, Mason, Caleb, Cole, Chase, Tanner, Hunter
""")
_EEUU_A = _lista("""
Smith, Johnson, Williams, Brown, Jones, Miller, Davis, Rodriguez, Wilson, Anderson, Taylor, Moore,
Jackson, Lee, Thompson, White, Harris, Clark, Lewis, Robinson, Walker, Young, Allen, King, Wright, Scott,
Hill, Flores, Green, Adams, Nelson, Baker, Hall, Rivera, Campbell, Mitchell, Carter, Roberts, Gomez,
Phillips, Evans, Turner, Diaz, Parker, Cruz, Edwards, Collins, Reyes, Stewart, Morris, Morales, Murphy,
Cook, Rogers, Gutierrez, Ortiz, Morgan, Cooper, Peterson, Bailey, Reed, Kelly, Howard, Ramos, Kim, Cox,
Ward, Richardson, Watson, Brooks, Wood, James, Bennett, Gray, Hughes, Price, Sanders, Myers, Long, Ross,
Foster, Powell, Jenkins, Perry, Russell, Sullivan, Bell, Coleman, Butler, Henderson, Barnes, Fisher,
Simmons, Patterson, Jordan, Reynolds, Hamilton, Graham, Wallace, Woods, West, Cole, Hayes
""")


# (nombres, apellidos) por nacionalidad; las claves son los nombres de paises.PAISES.
NOMBRES_POR_PAIS = {
    'Colombia': (_COLOMBIA_N, _COLOMBIA_A),
    'Brasil': (_BRASIL_N, _BRASIL_A),
    'Argentina': (_ARGENTINA_N, _ARGENTINA_A),
    'España': (_ESPANA_N, _ESPANA_A),
    'Inglaterra': (_INGLATERRA_N, _INGLATERRA_A),
    'Italia': (_ITALIA_N, _ITALIA_A),
    'Uruguay': (_URUGUAY_N, _URUGUAY_A),
    'Ecuador': (_ECUADOR_N, _ECUADOR_A),
    'Alemania': (_ALEMANIA_N, _ALEMANIA_A),
    'Francia': (_FRANCIA_N, _FRANCIA_A),
    'Arabia Saudita': (_ARABIA_N, _ARABIA_A),
    'Estados Unidos': (_EEUU_N, _EEUU_A),
}
