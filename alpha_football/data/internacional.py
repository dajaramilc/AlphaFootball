# -*- coding: utf-8 -*-
"""
Alpha Football — POOLS INTERNACIONALES (v0.8.8: plantillas reales).

Expone los equipos de la Copa Libertadores y la Champions League con plantillas
de jugadores REALES parodiados (OVR y edad fieles, mismo estilo que las ligas en
`data/premier.py`), en vez del relleno sintético anterior.

API:
    - DATOS_LIBERTADORES / DATOS_CHAMPIONS : datos crudos por club.
    - get_pool_libertadores() / get_pool_champions() : devuelven COPIAS FRESCAS
      de los Equipo (espejo de data/<liga>.get_liga()), para que el envejecimiento
      pasivo por temporada no se acumule sobre los globals del módulo.
    - POOL_LIBERTADORES / POOL_CHAMPIONS : instancias base (compatibilidad: las usa
      `competiciones.equipo_por_nombre`, v3.8.0).
    - _generar_jugadores_equipo(...) : se conserva para el relleno ficticio de copa.
"""

from __future__ import annotations

import logging
import random
from alpha_football.models import Equipo, Jugador

logger = logging.getLogger(__name__)

RASGOS = ["regateador", "lider", "rustico", "pulmon_de_hierro"]


def _atributos_exactos(ovr: int, posicion: str) -> tuple[int, int, int, int, int]:
    """
    Genera los 5 atributos (ataque, defensa, fisico, tecnica, mental) por posición
    garantizando que el promedio entero sea EXACTAMENTE `ovr` (misma técnica que
    premier.generar_atributos_por_posicion).
    """
    ovr_obj = min(max(int(ovr), 40), 99)
    if posicion == "POR":
        atributos = [15, ovr_obj + 15, ovr_obj + 5, ovr_obj - 10, ovr_obj + 10]
    elif posicion == "DEF":
        atributos = [ovr_obj - 25, ovr_obj + 15, ovr_obj + 10, ovr_obj - 10, ovr_obj + 10]
    elif posicion == "MED":
        atributos = [ovr_obj - 5, ovr_obj - 5, ovr_obj, ovr_obj + 10, ovr_obj]
    else:  # DEL
        atributos = [ovr_obj + 15, ovr_obj - 25, ovr_obj + 5, ovr_obj + 10, ovr_obj - 5]

    atributos = [max(10, min(99, v)) for v in atributos]
    objetivo = ovr_obj * 5
    for _ in range(60):
        actual = sum(atributos)
        if actual == objetivo:
            break
        paso = 1 if objetivo > actual else -1
        indices = [0, 1, 2, 3, 4]
        random.shuffle(indices)
        for idx in indices:
            nuevo = atributos[idx] + paso
            if 10 <= nuevo <= 99:
                atributos[idx] = nuevo
                break
    return tuple(atributos)  # type: ignore


def _construir_jugadores(lista_tuplas: list, id_start: int) -> list[Jugador]:
    """Construye los Jugador reales desde tuplas (nombre, apellido, pos, ovr, rasgo, edad)."""
    jugadores = []
    for i, datos in enumerate(lista_tuplas):
        try:
            nombre, apellido, pos, ovr, rasgo, edad = datos
        except Exception:
            # Tolerante: tupla mal formada -> jugador de banca neutro.
            nombre, apellido, pos, ovr, rasgo, edad = ("Sub", f"Banca {i}", "MED", 65, None, 24)
        atk, dfs, fis, tec, men = _atributos_exactos(int(ovr), pos)
        jugadores.append(Jugador(
            nombre=nombre, apellido=apellido, posicion=pos,
            ataque=atk, defensa=dfs, fisico=fis, tecnica=tec, mental=men,
            moral=70, rasgo=rasgo, edad=int(edad), id=id_start + i,
        ))
    return jugadores


def _generar_jugadores_equipo(ovr_promedio: int, id_start: int) -> list[Jugador]:
    """
    Genera una plantilla simplificada de 11 jugadores de RELLENO (sin nombres reales).
    Se conserva para los clubes que genera `competiciones.equipo_por_nombre` (v3.8.0)
    cuando un clasificado no está en ninguna liga ni en el banco.
    """
    posiciones = ["POR"] + ["DEF"] * 4 + ["MED"] * 3 + ["DEL"] * 3
    nombres_pool = ["Nico", "Lucas", "Mateo", "Alex", "Diego", "Franco", "Felipe", "Lucho", "Santi", "Juan", "Pedro"]
    apellidos_pool = ["Falso", "Tronco", "Viejo", "Parodia", "Lento", "Roto", "Malo", "Gomez", "Lopez", "Perez", "Silva"]

    jugadores = []
    for i, pos in enumerate(posiciones):
        ovr = max(40, min(95, ovr_promedio + random.randint(-4, 4)))
        atk, dfs, fis, tec, men = _atributos_exactos(ovr, pos)
        rasgo = random.choice(RASGOS) if random.random() < 0.25 else None
        jugadores.append(Jugador(
            nombre=nombres_pool[i % len(nombres_pool)],
            apellido=apellidos_pool[i % len(apellidos_pool)] + f" {i}",
            posicion=pos, ataque=atk, defensa=dfs, fisico=fis, tecnica=tec, mental=men,
            moral=70, rasgo=rasgo, edad=random.randint(20, 31), id=id_start + i,
        ))
    return jugadores


# ════════════════════════════════════════════════════════════════════════════
# DATOS REALES (parodiados) — formato por club:
#   "Nombre Largo": {ciudad, estrellas, estilo_dt, balance(crudo),
#                    jugadores: [(nombre, apellido, pos, ovr, rasgo, edad), ...]}
# El balance crudo se escala con market.BUDGET_SCALE en el builder.
# ════════════════════════════════════════════════════════════════════════════

DATOS_LIBERTADORES = {
    # v3.7.0 Uruguay/Ecuador: Peñarol y Nacional viven en data/uruguay.py; Barcelona SC y LDU en
    # data/ecuador.py. Fuera del banco (sin duplicados).
    "Colo Colo Roto": {
        "pais": "Chile", "ciudad": "Santiago", "estrellas": 3.5, "estilo_dt": "flickismo", "balance": 9000000,
        "jugadores": [
            ("Fernando", "de Palo", "POR", 69, None, 35),
            ("Eduardo", "Villa Usada", "POR", 70, None, 22),
            ("Jonathan", "Villagra-albo", "DEF", 69, None, 25),
            ("Joaquín", "Sosita", "DEF", 72, None, 24),
            ("Iván", "Romanó", "DEF", 72, None, 20),
            ("Diego", "Olla", "DEF", 75, None, 23),
            ("Jeyson", "Rojizo", "DEF", 75, None, 24),
            ("Miguel", "Espada de Toledo", "DEF", 74, None, 22),
            ("Víctor", "Mendicante", "MED", 73, None, 27),
            ("Tomas", "Alarcon-alarma", "MED", 70, None, 27),
            ("Álvaro", "Madriguera", "MED", 71, None, 31),
            ("Sebastián", "Vegano", "MED", 70, None, 20),
            ("Bastián", "Silva Cacique", "MED", 70, None, 22),
            ("Francisco", "Merchante", "DEL", 69, None, 20),
            ("Javier", "Correa de Perro", "DEL", 70, None, 34),
            ("Lautaro", "Pastrami", "DEL", 72, None, 24),
            ("Marcos", "Bolados-bolado", "DEL", 70, "regateador", 30),
            ("Leandro", "Hernandote", "DEL", 69, None, 21),
            ("Arnaldo", "Castillo de Naipes", "DEL", 75, None, 29),
            ("Alonso", "Holgazancito", "DEF", 69, None, 18),
            ("Bruno", "Torre Mocha", "DEF", 70, None, 18),
            ("Arturo", "Vidal-king", "MED", 78, "pulmon_de_hierro", 39),
        ],
    },
    "Olimpia Abuelo": {
        "pais": "Paraguay", "ciudad": "Asuncion", "estrellas": 3.5, "estilo_dt": "haramball", "balance": 7000000,
        "jugadores": [
            ("Gastón", "Olvido", "POR", 71, None, 33),
            ("Lucas", "Berza", "POR", 70, None, 25),
            ("Bryan", "Venta Berry", "DEF", 68, None, 29),
            ("Tim", "Sin Peine", "DEF", 67, None, 32),
            ("Gustavo", "Vargas-franja", "DEF", 66, None, 25),
            ("Mateo", "Gamarra-franjeado", "DEF", 67, None, 26),
            ("César", "Ol Miedo", "DEF", 70, None, 23),
            ("Juan", "Veraneante", "DEF", 74, None, 27),
            ("Esteban", "Matute", "DEF", 70, None, 24),
            ("Raúl", "Cacerola", "DEF", 66, None, 35),
            ("Juan", "Alfarero", "MED", 69, None, 27),
            ("Richard", "Ortigado", "MED", 68, None, 36),
            ("Fernando", "Cardo Santo", "MED", 67, None, 25),
            ("Alex", "Francotirador", "MED", 68, None, 25),
            ("Sebastian", "Quintal", "MED", 75, None, 23),
            ("Rubén", "Lezna", "MED", 66, None, 22),
            ("Richard", "Cachorrito", "MED", 74, None, 30),
            ("Luis", "Abrelatas", "MED", 67, None, 22),
            ("Gabriel", "Avalos Poste", "DEL", 76, None, 35),
            ("Derlis", "Gonzalez-crack", "DEL", 74, "regateador", 32),
            ("Sebastián", "Ferrería Guaraní", "DEL", 75, None, 28),
            ("Rodney", "Redes Sociales", "DEL", 74, None, 26),
        ],
    },
    "Bolivar Sin Aire": {
        "pais": "Bolivia", "ciudad": "La Paz", "estrellas": 3.5, "estilo_dt": "haramball", "balance": 6500000,
        "jugadores": [
            ("Juan", "Lopecito", "POR", 69, None, 20),
            ("Diego", "Mendrugo", "POR", 66, None, 36),
            ("Jesús", "Secreto", "DEF", 71, None, 32),
            ("Xavier", "Arriaga Arriba", "DEF", 70, None, 32),
            ("José", "Sagrado Corazón", "DEF", 69, None, 32),
            ("Luis", "Paz y Salvo", "DEF", 66, None, 22),
            ("Leonardo", "Zabaleta", "DEF", 70, None, 23),
            ("Anderson", "Ay Guana", "DEF", 67, None, 20),
            ("Heiden", "Buitrón", "DEF", 66, None, 20),
            ("Richet", "Ricota", "DEF", 71, None, 28),
            ("Ervin", "Vaca Paceña", "MED", 68, None, 22),
            ("Robson", "Mateíto", "MED", 70, None, 24),
            ("Lucas", "Chavez-oxigeno", "MED", 66, None, 23),
            ("John", "Garciado", "MED", 73, None, 26),
            ("Carlos", "Cejas", "MED", 68, None, 22),
            ("Leonel", "Justiniano", "MED", 70, None, 34),
            ("Matías", "Galán Lindo", "MED", 67, None, 20),
            ("Erwin", "Quijote", "MED", 70, None, 30),
            ("Jhon", "Velazón", "DEL", 71, None, 23),
            ("Billy", "Arcén", "DEL", 70, None, 28),
            ("Bruno", "Mirandolino", "DEL", 70, None, 28),
            ("Dairon", "Asperilla", "DEL", 68, None, 34),
        ],
    },
    "Universitario de la U": {
        "pais": "Perú", "ciudad": "Lima", "estrellas": 3.2, "estilo_dt": "cruyffismo", "balance": 6000000,
        "jugadores": [
            ("Diego", "Romeral", "POR", 73, None, 25),
            ("Caín", "Faraón", "DEF", 73, None, 32),
            ("Williams", "Ribereño", "DEF", 67, None, 34),
            ("Anderson", "Santamaria-crema", "DEF", 68, "rustico", 34),
            ("Matías", "Bendito Seas", "DEF", 68, None, 34),
            ("Jesús", "Castillejo", "MED", 68, None, 25),
            ("Héctor", "Fértil", "MED", 73, None, 32),
            ("José", "Riverita", "DEL", 69, None, 29),
            ("Jhefferson", "Rodriguito", "POR", 67, None, 20),
            ("Juan", "Requemado", "MED", 72, None, 27),
            ("Jairo", "Caracola", "MED", 70, None, 27),
            ("Gianluca", "Lápida", "DEL", 67, None, 36),
            ("Edison", "Flores-orejas", "DEL", 72, "regateador", 32),
            ("Alex", "Valera-gol", "DEL", 73, None, 30),
            ("Jordan", "Güiro", "MED", 70, None, 28),
            ("Jorge", "Murrugarra-garra", "MED", 67, "pulmon_de_hierro", 29),
            ("Andy", "Polo Norte", "DEL", 69, None, 32),
            ("Hugo", "Anca de Rana", "DEF", 71, None, 28),
            ("Adrian", "Quirófano", "MED", 71, None, 27),
            ("Lisandro", "Azúcar Gris", "DEL", 68, None, 36),
            ("César", "Inca Inga", "DEF", 72, None, 24),
            ("Fabián", "Cabañita", "MED", 67, None, 21),
        ],
    },
    # v3.7.0: Boca y Palmeiras viven en sus ligas (Boca Grande, Palmerinha); fuera del banco.
}

# Solo clubes cuyo país no tiene liga en el juego: los alemanes y franceses viven en la suya.
DATOS_CHAMPIONS = {
    # v3.7.0: Juventus (Piamonte Calcio), Inter y Milan pasaron a data/seriea.py (Serie A).
    "Benfica Maldito": {
        "lugar": 3, "pais": "Portugal", "ciudad": "Lisboa", "estrellas": 4.0, "estilo_dt": "flickismo", "balance": 25000000,
        "jugadores": [
            ("Vangelis", "Pavo Lidia", "DEL", 82, None, 28),
            ("Fredrik", "Aurículas", "MED", 81, None, 31),
            ("Anatoliy", "Turbina", "POR", 80, None, 25),
            ("Rafa", "Raya Fina", "MED", 80, None, 33),
            ("Dodi", "Lucas Bacalao", "DEL", 80, None, 29),
            ("Andreas", "Chile de Rup", "DEL", 80, None, 22),
            ("Alexander", "Bah Humbug", "DEF", 78, None, 29),
            ("Georgiy", "Sudoku", "MED", 78, None, 24),
            ("Jhon", "Duranazo Raso", "DEL", 78, None, 23),
            ("Tomás", "Arañazo", "DEF", 78, None, 24),
            ("Leandro", "Barreiro-barrio", "MED", 77, "pulmon_de_hierro", 26),
            ("Jakub", "Camino", "MED", 77, None, 24),
            ("Enzo", "Barrenechea-barreno", "MED", 77, None, 25),
            ("Clement", "Lengletazo", "DEF", 77, None, 31),
            ("Samuel", "Dahl-sueco", "DEF", 75, None, 23),
            ("Bruma", "Neblina", "DEL", 75, None, 32),
            ("Gianluca", "Prestado", "DEL", 75, None, 20),
            ("Alessandro", "Circo", "DEF", 74, None, 23),
            ("Manu", "Silbido", "MED", 72, None, 25),
            ("Samuel", "Sudoroso", "POR", 70, None, 24),
            ("Gonçalo", "Mora Entera", "MED", 66, None, 20),
            ("Joshua", "Windows", "DEF", 66, None, 21),
        ],
    },
    "Puerto FC": {
        "lugar": 4, "pais": "Portugal", "ciudad": "Oporto", "estrellas": 4.0, "estilo_dt": "haramball", "balance": 22000000,
        "jugadores": [
            ("Diogo", "Costa-muro", "POR", 86, "lider", 27),
            ("Victor", "Froholdt-danes", "MED", 82, None, 20),
            ("Jakub", "Kiwi", "DEF", 82, None, 26),
            ("Jan", "Venado", "DEF", 82, None, 30),
            ("Gabri", "Veiga-gallego", "MED", 80, "regateador", 24),
            ("Alan", "Varelazo", "MED", 80, None, 25),
            ("Samu", "Rayo Samu", "DEL", 80, None, 22),
            ("Alberto", "Acantilado", "DEF", 78, None, 23),
            ("Pablo", "Padrenuestro", "MED", 78, None, 29),
            ("Pepê", "Pepino", "DEL", 77, None, 29),
            ("Wendell", "Silva", "DEL", 77, None, 31),
            ("William", "Gomina", "DEL", 77, None, 20),
            ("Francisco", "Morocho", "DEF", 76, None, 27),
            ("Borja", "Saínete", "DEL", 76, None, 25),
            ("Martim", "Fernandiño", "DEF", 76, None, 20),
            ("Hwang", "Bien Bueno", "MED", 76, None, 30),
            ("Nehuén", "Perezinho", "DEF", 76, None, 26),
            ("Stephen", "San Eustaquio", "MED", 74, None, 29),
            ("Zaidu", "Sinusitis", "DEF", 74, None, 29),
            ("Oskar", "Piensa Tú", "MED", 74, None, 18),
            ("Cláudio", "Ramillete", "POR", 73, None, 35),
            ("Dominik", "Pirpiri", "DEF", 73, None, 22),
        ],
    },
    # ── v3.7.0 relleno copas: clubes europeos para completar la Champions (RELLENO_CHAMPIONS) ──
    "Sporting Sin Gyokeres": {
        "lugar": 11, "pais": "Portugal", "ciudad": "Lisboa", "estrellas": 4.0, "estilo_dt": "flickismo", "balance": 24000000,
        "jugadores": [
            ("Rodrigo", "Zalamero", "MED", 82, None, 27),
            ("Luis", "Suarez-el-otro", "DEL", 82, None, 29),
            ("Maxi", "Araujo-charrua", "MED", 81, "pulmon_de_hierro", 26),
            ("Rui", "Silva-leon", "POR", 81, None, 32),
            ("Goncalo", "Inacio-zurdo", "DEF", 80, None, 25),
            ("Geny", "Catamo-catamaran", "MED", 79, "pulmon_de_hierro", 25),
            ("Zeno", "Debast-debate", "DEF", 78, None, 23),
            ("Eduardo", "Quaresma-cuaresma", "DEF", 78, None, 24),
            ("Altimira", "Mira Alto", "MED", 77, None, 25),
            ("Fresneda", "Fresnedal", "DEF", 76, None, 22),
            ("Fotis", "Ioannidis-griego", "DEL", 76, None, 26),
            ("Nuno", "Santos Pecados", "MED", 75, None, 31),
            ("Georgios", "Vago Anís", "DEF", 75, None, 25),
            ("Silas", "Patito Feo", "MED", 74, None, 22),
            ("Issa", "Dumbo", "MED", 73, None, 23),
            ("Joao", "Virginia-virgen", "POR", 72, None, 26),
            ("Luis", "Guillermito", "MED", 72, None, 20),
            ("Ibrahima", "Babieca", "DEF", 72, None, 21),
            ("Rafael", "Nel Pastel", "DEL", 68, None, 21),
            ("Nestory", "Irá Cunda", "MED", 70, None, 20),
            ("João", "Simetría", "MED", 70, None, 19),
            ("Jesse", "Derribado", "MED", 68, None, 19),
        ],
    },
    "Ajax de Amsterdamnada": {
        "lugar": 12, "pais": "Países Bajos", "ciudad": "Amsterdam", "estrellas": 3.8, "estilo_dt": "cruyffismo", "balance": 18000000,
        "jugadores": [
            ("Marc", "Estatua", "POR", 82, None, 34),
            ("Julian", "Brandy", "MED", 82, None, 30),
            ("Youri", "Baas-jefe", "DEF", 78, None, 23),
            ("Marcos", "Da Vinci", "DEL", 78, None, 23),
            ("Caio", "Caído Enrique", "DEF", 77, None, 29),
            ("Kasper", "Dolberg-dolar", "DEL", 77, None, 29),
            ("Oscar", "Gloukh-glu", "MED", 77, "regateador", 22),
            ("Davy", "Klaassen-clasico", "MED", 76, None, 33),
            ("Steven", "Casa del Monte", "DEL", 76, None, 35),
            ("Daley", "Cegato", "DEF", 75, "lider", 36),
            ("Tolu", "Aro de Oro", "DEL", 75, None, 26),
            ("Maher", "Carrizo Carrusel", "DEL", 74, "regateador", 20),
            ("Oliver", "Edvardsen-eduardo", "DEL", 72, None, 27),
            ("Lucas", "Rosa-rosado", "DEF", 72, "pulmon_de_hierro", 26),
            ("Anton", "Gaaei-gaita", "DEF", 71, None, 24),
            ("Owen", "Vino y Dal", "DEF", 71, None, 27),
            ("Jorthy", "Mokasín", "MED", 71, None, 18),
            ("Maarten", "País Bajo", "POR", 71, None, 28),
            ("Dies", "Diez Gansos", "DEF", 70, None, 20),
            ("Aaron", "Bouwman-obrero", "DEF", 68, None, 19),
            ("Abdellah", "Guasón", "MED", 66, None, 17),
        ],
    },
    "PSV Eindhofen": {
        "lugar": 13, "pais": "Países Bajos", "ciudad": "Eindhoven", "estrellas": 3.9, "estilo_dt": "flickismo", "balance": 20000000,
        "jugadores": [
            ("Ivan", "Perisic-veterano", "DEL", 81, "pulmon_de_hierro", 37),
            ("Mauro", "Junior-junior", "DEF", 81, None, 27),
            ("Jerdy", "Schouten-escudo", "DEF", 80, "lider", 29),
            ("Sergino", "Dest-destello", "DEF", 79, None, 26),
            ("Guus", "Til-tilde", "MED", 78, None, 29),
            ("Lutsharel", "Trufa", "DEF", 78, None, 26),
            ("Ricardo", "Pepi-pepino", "DEL", 78, None, 23),
            ("Filip", "Costilla", "DEF", 77, None, 34),
            ("Dennis", "Man-hombre", "DEL", 77, None, 28),
            ("Kodai", "Sano y Salvo", "MED", 77, None, 23),
            ("Alassane", "Plea-pleito", "DEL", 77, None, 33),
            ("Sven", "Mi Mansión", "MED", 77, None, 26),
            ("Matej", "Kovar-kovacho", "POR", 77, None, 26),
            ("Yarek", "Yarekipa", "DEF", 77, None, 21),
            ("Paul", "Wanner-wanabi", "MED", 76, "regateador", 21),
            ("Ryan", "Flamingo-flamenco", "DEF", 76, None, 23),
            ("Nick", "Oliva", "POR", 75, None, 31),
            ("Esmir", "Bajraktarevic-bajon", "DEL", 74, "regateador", 21),
            ("Ruben", "van Bombón", "DEL", 74, None, 22),
            ("Armando", "Obispo-cura", "DEF", 74, "rustico", 27),
            ("Noah", "Fernandeau", "MED", 67, None, 18),
            ("Isaac", "Bobadilla", "MED", 67, None, 21),
        ],
    },
    "Feyenoord de Rottendam": {
        "lugar": 14, "pais": "Países Bajos", "ciudad": "Rotterdam", "estrellas": 3.8, "estilo_dt": "kloppismo", "balance": 17000000,
        "jugadores": [
            ("Tsuyoshi", "Watanabe-wasabi", "DEF", 78, "rustico", 29),
            ("Luciano", "Valente-valiente", "MED", 77, "regateador", 23),
            ("Sem", "Steijn-estaño", "MED", 77, None, 25),
            ("Anis", "Hadj Moussa-musaka", "DEL", 77, "regateador", 24),
            ("Jordan", "Bos-jefe", "DEF", 76, None, 24),
            ("Givairo", "Read-lector", "DEF", 76, "pulmon_de_hierro", 20),
            ("Oussama", "Targhalline-tarjeta", "MED", 76, None, 24),
            ("Mika", "Mármol Frío", "DEF", 75, None, 25),
            ("Charles", "van Jugo", "MED", 75, None, 28),
            ("Jeremiah", "San Justo", "DEF", 74, None, 30),
            ("Gjivai", "Ezequiel", "MED", 74, None, 22),
            ("Jakub", "Moder-moda", "MED", 74, None, 27),
            ("Gijs", "Smal-flaco", "DEF", 73, None, 29),
            ("Thomas", "Belén", "DEF", 73, None, 25),
            ("Jordan", "Lo Tumba", "DEF", 73, None, 28),
            ("Tjark", "Seriote", "POR", 72, None, 23),
            ("Luka", "Iván Usado", "MED", 71, None, 28),
            ("Gonzalo", "Borges-jorge", "DEL", 71, None, 25),
            ("Gaoussou", "Diarquía", "DEL", 70, None, 24),
            ("Nacho", "Ferri Boat", "DEL", 70, None, 22),
            ("Thijs", "Campo de Cuervos", "MED", 67, None, 19),
            ("Tobias", "van den Chucrut", "DEL", 66, None, 19),
            ("Liam", "Bocina", "POR", 65, None, 30),
        ],
    },
    "Club Brujas": {
        "lugar": 15, "pais": "Bélgica", "ciudad": "Brujas", "estrellas": 3.6, "estilo_dt": "anchelottismo", "balance": 15000000,
        "jugadores": [
            ("Yann", "Sommer-gato", "POR", 84, None, 38),
            ("Hans", "Vanaken-capitan", "MED", 81, "lider", 34),
            ("Brandon", "Mechele-mechon", "DEF", 78, "rustico", 33),
            ("Jan", "Virgilio", "DEL", 76, None, 20),
            ("Joel", "Ordonez-ordenado", "DEF", 76, None, 22),
            ("Carlos", "Forbs-forbes", "MED", 75, "regateador", 22),
            ("Nicolo", "Tresoldi-tres", "DEL", 75, None, 22),
            ("Joaquin", "Seys-seis", "DEF", 74, "pulmon_de_hierro", 21),
            ("Félix", "Mariscal", "MED", 73, None, 23),
            ("Freddie", "Potaje", "MED", 73, None, 23),
            ("Romeo", "Vermant-vermut", "DEL", 73, None, 22),
            ("Kyriani", "Sabbe-sabio", "DEF", 72, None, 21),
            ("Lee", "Han Solo", "DEF", 72, None, 24),
            ("Hugo", "Vetlesen-veleta", "MED", 71, None, 26),
            ("Hugo", "Síquico", "MED", 70, None, 24),
            ("Nordin", "Jackers-jaque", "POR", 70, None, 29),
            ("Mamadou", "Diakhon-diacono", "MED", 70, None, 21),
            ("Jorne", "Espinilleras", "DEF", 70, None, 21),
            ("Lynnt", "Olor", "MED", 66, None, 23),
            ("Matteo", "Damas Chinas", "DEF", 65, None, 22),
            ("Andre", "Garciola", "DEF", 63, None, 19),
            ("Andrej", "Vaso Lleno", "DEL", 61, None, 19),
        ],
    },
    "Celtic de Glasgow Lluvioso": {
        "lugar": 16, "pais": "Escocia", "ciudad": "Glasgow", "estrellas": 3.6, "estilo_dt": "artetismo", "balance": 16000000,
        "jugadores": [
            ("Alistair", "Johnston-juanito", "DEF", 78, "pulmon_de_hierro", 28),
            ("Cameron", "Carter-Vickers-cartero", "DEF", 78, "rustico", 28),
            ("Callum", "McGregor-capitan", "MED", 77, "lider", 33),
            ("Kieran", "Tierney-tierno", "DEF", 77, None, 29),
            ("Jota", "Bailable", "DEL", 76, None, 20),
            ("Benjamin", "Nygren-negro", "MED", 75, "regateador", 25),
            ("Liam", "Scales-escalera", "DEF", 75, None, 28),
            ("Reo", "Hatate-hatatito", "MED", 74, None, 28),
            ("Kasper", "Jogo Bonito", "DEL", 74, None, 26),
            ("Auston", "Trusty-confiable", "DEF", 74, None, 28),
            ("Alex", "Ox Buey", "MED", 73, None, 33),
            ("Yang", "Sin Yin", "DEL", 73, None, 24),
            ("Haissem", "Hazaña", "DEL", 73, None, 24),
            ("Luke", "McCowan-vaca", "MED", 72, None, 29),
            ("Mika", "Barroco", "MED", 72, None, 22),
            ("James", "Corre Forrest", "DEL", 72, None, 35),
            ("Sebastian", "Tounekti-tunecino", "DEL", 72, "regateador", 24),
            ("Viljami", "Sinisalo-sinsal", "POR", 71, None, 25),
            ("Anthony", "Ralo", "DEF", 70, None, 28),
            ("Colby", "Don Iván", "DEF", 68, None, 20),
            ("Dane", "Murallita", "DEF", 67, None, 23),
            ("Ross", "Duende", "POR", 61, None, 28),
        ],
    },
    "Galatasaray Kebab": {
        "lugar": 17, "pais": "Turquía", "ciudad": "Estambul", "estrellas": 4.0, "estilo_dt": "anchelottismo", "balance": 24000000,
        "jugadores": [
            ("Victor", "Osimhen-mascara", "DEL", 85, "pulmon_de_hierro", 27),
            ("Lucas", "Torreira-torrija", "MED", 81, "rustico", 30),
            ("Baris", "Alper Yilmaz-baron", "MED", 80, "regateador", 26),
            ("Gabriel", "Sara-sarita", "MED", 80, None, 27),
            ("Ugurcan", "Cakir-cakiri", "POR", 80, None, 30),
            ("Davinson", "Sanchez-tumaco", "DEF", 80, "rustico", 30),
            ("Leroy", "Sane-luz", "MED", 80, "regateador", 30),
            ("Yunus", "Akgun-yunque", "MED", 79, "regateador", 26),
            ("Abdulkerim", "Bardakci-bardo", "DEF", 79, None, 32),
            ("Mario", "Lemina-lamina", "MED", 78, None, 33),
            ("Roland", "Sallai-salami", "DEF", 78, "pulmon_de_hierro", 29),
            ("Wilfried", "Singo-cingo", "DEF", 78, None, 25),
            ("Ilkay", "Gundogan-gundo", "MED", 78, "lider", 36),
            ("Lesley", "Hugo Chuky", "MED", 76, None, 22),
            ("Eren", "Elmali-manzana", "DEF", 75, None, 26),
            ("Ismail", "Jakobs-jacobo", "DEF", 75, None, 27),
            ("Victor", "Almirante Nelson", "DEF", 74, None, 28),
            ("Gunay", "Guvenc-guante", "POR", 72, None, 35),
            ("Kazımcan", "Karate", "DEF", 67, None, 23),
            ("Can", "Buen Güer", "DEL", 64, None, 18),
            ("Berat", "Luz Tenue", "DEL", 62, None, 19),
        ],
    },
    "Lata Bull Salzburgo": {
        "lugar": 18, "pais": "Austria", "ciudad": "Salzburgo", "estrellas": 3.4, "estilo_dt": "kloppismo", "balance": 13000000,
        "jugadores": [
            ("Haris", "Tabaquito", "DEL", 76, None, 32),
            ("Dominik", "Schmidcito", "DEF", 75, None, 28),
            ("Yorbe", "Vertessen-vertice", "DEL", 72, "regateador", 25),
            ("Karim", "Con Té", "DEL", 71, None, 22),
            ("Abubakr", "Barril", "MED", 70, None, 26),
            ("Stefan", "Lainer-lana", "DEF", 70, "pulmon_de_hierro", 34),
            ("Nikolas", "Verás Nieve", "DEF", 70, None, 23),
            ("Frans", "Kratzig-rasguno", "DEF", 70, None, 23),
            ("Umut", "Tu Humo", "MED", 70, None, 22),
            ("Christian", "Frutilla", "POR", 70, None, 26),
            ("Kévin", "Bomba", "DEF", 70, None, 24),
            ("Leandro", "Morralla", "DEF", 69, None, 22),
            ("Tim", "Drexler Jorge", "DEF", 69, None, 21),
            ("Gaoussou", "Día Quité", "MED", 68, None, 21),
            ("Soumaila", "Diabate-diablo", "MED", 68, "rustico", 22),
            ("Damir", "Redecilla", "MED", 68, None, 23),
            ("Sota", "Kitano-quitano", "MED", 68, "regateador", 22),
            ("Bartosz", "Mazurca", "MED", 67, None, 19),
            ("Anrie", "Persecución", "DEF", 66, None, 22),
            ("Christian", "Zawieschitzky-zeta", "POR", 65, None, 19),
            ("Edmund", "Baidoo-baile", "DEL", 65, "regateador", 20),
            ("Justin", "O More Yo", "MED", 64, None, 23),
        ],
    },
    "Dinamo de Zagreb Ajedrez": {
        "lugar": 19, "pais": "Croacia", "ciudad": "Zagreb", "estrellas": 3.3, "estilo_dt": "anchelottismo", "balance": 11000000,
        "jugadores": [
            ("Dion", "Beljo-bello", "DEL", 78, None, 24),
            ("Mislav", "Orsai", "DEL", 75, None, 33),
            ("Scott", "McKenna-mecha", "DEF", 75, None, 30),
            ("Miha", "Conejo", "MED", 74, None, 32),
            ("Mateo", "Lisica-lisa", "DEL", 73, None, 23),
            ("Sergi", "Dominguez-domingo", "DEF", 73, None, 21),
            ("Josip", "Misic-misa", "MED", 72, "lider", 32),
            ("Luka", "Stojkovic-estoico", "MED", 72, None, 23),
            ("Moris", "Valincic-valija", "DEF", 71, None, 24),
            ("Niko", "Galés", "DEF", 71, None, 25),
            ("Arber", "Hoxha-hoja", "DEL", 70, "regateador", 28),
            ("Stjepan", "Radial", "DEF", 70, None, 29),
            ("Ivan", "Nevistic-nevera", "POR", 69, None, 28),
            ("Bruno", "Goda-goda", "DEF", 69, None, 28),
            ("Lukas", "Kacavenda-cacao", "MED", 67, None, 23),
            ("Smail", "Previsto", "DEL", 67, None, 31),
            ("Matteo", "Vino Lof", "DEF", 67, None, 21),
            ("Robert", "Mudanza", "MED", 65, None, 29),
            ("Ivan", "Filipino", "POR", 65, None, 32),
            ("Marko", "Cebiche", "DEF", 65, None, 19),
            ("Aleks", "Estoy Acá", "DEL", 65, None, 22),
            ("Sven", "Sunita", "MED", 64, None, 19),
        ],
    },
    "Shakhtar Donetsko": {
        "lugar": 20, "pais": "Ucrania", "ciudad": "Donetsk", "estrellas": 3.4, "estilo_dt": "dezerbismo", "balance": 12000000,
        "jugadores": [
            ("Mykola", "Matviyenko-matador", "DEF", 77, "lider", 30),
            ("Valeriy", "Bondar-bondad", "DEF", 75, "rustico", 27),
            ("Dmytro", "Riznyk-riesgo", "POR", 74, None, 27),
            ("Pedrinho", "Pedrito-shakhtar", "MED", 74, "regateador", 28),
            ("Oleksandr", "Caravana", "DEF", 73, None, 34),
            ("Dmytro", "Kryskiv-crisis", "MED", 72, None, 26),
            ("Pedro", "Henrique-enrique", "DEF", 72, None, 24),
            ("Prosper", "Próspero Año", "DEL", 72, None, 23),
            ("Marlon", "Brando", "DEF", 72, None, 31),
            ("Vinicius", "Tobias-tobi", "DEF", 71, None, 22),
            ("Kauan", "Elias-elias", "DEL", 71, None, 20),
            ("Lassina", "Traore-tractor", "DEL", 71, None, 25),
            ("Marlon", "Gomes-goma", "MED", 70, None, 23),
            ("Alisson", "Alisado", "DEL", 70, None, 21),
            ("Irakli", "Azarovi-azar", "DEF", 70, None, 24),
            ("Eguinaldo", "Eguinaldo-ego", "MED", 70, "regateador", 22),
            ("Newerton", "Newerton-nuevo", "DEL", 70, None, 21),
            ("Yehor", "Nazarena", "MED", 69, None, 29),
            ("Maryan", "Sueco Falso", "MED", 69, None, 29),
            ("Kiril", "Fesyun-fiesta", "POR", 68, None, 24),
            ("Alaa", "Gramo", "DEF", 67, None, 25),
            ("Lucas", "Herrero de Mina", "DEL", 67, None, 20),
        ],
    },
    # v3.7.0 relleno copas: fin de clubes europeos
}

# v3.7.0: clubes que completan las copas (sub-proyecto 6). Todos existen en DATOS_CHAMPIONS /
# DATOS_LIBERTADORES con plantel real parodiado (20-25) y campo 'pais'.
RELLENO_CHAMPIONS: list[str] = [
    # Portugal (3)
    "Benfica Maldito", "Puerto FC", "Sporting Sin Gyokeres",
    # Países Bajos (3)
    "Ajax de Amsterdamnada", "PSV Eindhofen", "Feyenoord de Rottendam",
    # Bélgica, Escocia, Turquía, Austria, Croacia, Ucrania (1 c/u)
    "Club Brujas", "Celtic de Glasgow Lluvioso", "Galatasaray Kebab", "Lata Bull Salzburgo",
    "Dinamo de Zagreb Ajedrez", "Shakhtar Donetsko",
]
RELLENO_LIBERTADORES: list[str] = [
    "Colo Colo Roto", "Olimpia Abuelo", "Universitario de la U", "Bolivar Sin Aire",
]

# v0.7: nombre corto (anti-solapamiento en tabla/bracket de copa).
_NOMBRES_CORTOS_INTL = {
    "Colo Colo Roto": "Colo Colo", "Olimpia Abuelo": "Olimpia",
    "Bolivar Sin Aire": "Bolívar", "Universitario de la U": "Universitario",
    "Benfica Maldito": "Benfica", "Puerto FC": "Puerto",
    # v3.7.0 relleno copas
    "Sporting Sin Gyokeres": "Sporting", "Ajax de Amsterdamnada": "Ajax", "PSV Eindhofen": "PSV",
    "Feyenoord de Rottendam": "Feyenoord", "Club Brujas": "Brujas", "Celtic de Glasgow Lluvioso": "Celtic",
    "Galatasaray Kebab": "Galatasaray", "Lata Bull Salzburgo": "Salzburgo",
    "Dinamo de Zagreb Ajedrez": "Dinamo Zagreb", "Shakhtar Donetsko": "Shakhtar",
}


def _budget_scale() -> float:
    """Factor de escalado de presupuesto, igual que las ligas (market.BUDGET_SCALE)."""
    try:
        from alpha_football.market import BUDGET_SCALE
        return float(BUDGET_SCALE)
    except Exception:
        return 8.0


def _construir_pool(datos_dict: dict, id_base: int) -> list[Equipo]:
    """Construye una lista FRESCA de Equipo desde un dict de datos crudos."""
    bs = _budget_scale()
    equipos = []
    for idx, (nombre, meta) in enumerate(datos_dict.items()):
        try:
            team_id = id_base + meta.get("lugar", idx) * 60   # 'lugar': su puesto de siempre, para no cambiarle el código a sus jugadores
            jugadores = _construir_jugadores(meta.get("jugadores", []), team_id)
            eq = Equipo(
                nombre=nombre,
                ciudad=meta.get("ciudad", "Internacional"),
                estrellas=meta.get("estrellas", 3.5),
                estilo_dt=meta.get("estilo_dt", "cruyffismo"),
                balance=int(meta.get("balance", 10000000) * bs),
                jugadores=jugadores,
            )
            eq.nombre_corto = _NOMBRES_CORTOS_INTL.get(nombre, "")
            equipos.append(eq)
        except Exception as e_eq:
            logger.warning(f"No se pudo construir el club internacional '{nombre}': {e_eq}")
    return equipos


def get_pool_libertadores() -> list[Equipo]:
    """Copia fresca de los clubes de la Copa Libertadores (para envejecer sin compoundear)."""
    return _construir_pool(DATOS_LIBERTADORES, 600)


def get_pool_champions() -> list[Equipo]:
    """Copia fresca de los clubes de la Champions League."""
    return _construir_pool(DATOS_CHAMPIONS, 1200)


# Instancias base (compatibilidad; v3.8.0: el motor usa get_pool_* frescos).
POOL_LIBERTADORES = get_pool_libertadores()
POOL_CHAMPIONS = get_pool_champions()
