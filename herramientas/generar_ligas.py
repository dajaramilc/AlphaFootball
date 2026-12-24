# -*- coding: utf-8 -*-
"""
Escribe alpha_football/data/{alemania,segunda_alemania,francia,segunda_francia,arabia,mls}.py.

    python herramientas/generar_ligas.py [carpeta_de_datos]

Lee ligas/<liga>.json (plantillas reales), nombres/<liga>-entrada.txt (clubes y los 24 elegidos) y
nombres/<liga>.txt (real=parodia). Mientras falte un nombre usa el de la entrada y lo cuenta al final.
Se puede volver a correr las veces que haga falta.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from alpha_football.posiciones import desde_codigo, PUESTOS  # noqa: E402

# liga: (tipo, división, id base de sus jugadores, estrellas: media que vale 0, puntos por estrella)
LIGAS = {
    'alemania': ('alemania', 1, 60000, 62.0, 4.8), 'segunda_alemania': ('alemania', 2, 63000, 59.0, 4.2),
    'francia': ('francia', 1, 66000, 62.0, 4.8), 'segunda_francia': ('francia', 2, 69000, 56.0, 4.5),
    'arabia': ('arabia', 1, 72000, 61.0, 4.4), 'mls': ('mls', 1, 75000, 58.0, 4.6),
}
ESTRELLAS_MIN, ESTRELLAS_MAX = 2.0, 5.0
# club de la entrada: (ciudad, estadio, nombre corto), todo de parodia
CLUBES = {
    'Bayerna de Munich': ('Múnich de Mentiras', 'Alianza Arenosa', 'Bayerna'),
    'Borussia Dormund': ('Dortmundo', 'Signal Iduna Siesta', 'Dormund'),
    'Bayer Neverkusen': ('Leverkusen Nunca', 'BayArena Movediza', 'Neverkusen'),
    'Leipzig Te Da Alas': ('Leipzig Acelerado', 'Red Bull Arrebato', 'Leipzig'),
    'Stuttgarra': ('Stuttgart del Garrote', 'Mercedes Bache', 'Stuttgarra'),
    'Salchicha de Frankfurt': ('Frankfurt Ahumado', 'Waldestadio con Mostaza', 'Salchicha'),
    'Mönchen-Trabalenguas': ('Gladbach Impronunciable', 'Borussia Sin Aliento', 'Mönchen'),
    'Hamburguesa SV': ('Hamburgo a la Parrilla', 'Volksparque Con Queso', 'Hamburguesa'),
    'Músicos de Bremen': ('Bremen Sinfónico', 'Weser al Agua', 'Bremen'),
    'Colonia Perfume': ('Colonia Aromática', 'RheinEnergie Agotada', 'Colonia'),
    'Unión Sin Muro': ('Berlín Derribado', 'La Vieja Cabaña', 'Unión'),
    'Schalke Cero Puntos': ('Gelsenkirchen Triste', 'Veltins Sin Cerveza', 'Schalke 0'),
    'Lobos de Wolfsburgo': ('Wolfsburgo Aullón', 'Volkswagen Averiada', 'Lobos'),
    'Berlina Rellena': ('Berlín de Crema', 'Olímpico con Azúcar', 'Berlina'),
    'Sankt Pirata': ('Puerto de Hamburgo', 'Millerntor al Abordaje', 'Pirata'),
    'Hannover 69': ('Hannover Sugerente', 'Niedersachsen Picante', 'Hannover 69'),
    'Kaiser Chucrut': ('Kaiserslautern Fermentado', 'Fritz-Walter Encurtido', 'Chucrut'),
    'Nuremberguer': ('Núremberg Doble Carne', 'Max-Morlock con Papas', 'Nurember'),
    'Bochumbia': ('Bochum Bailón', 'Ruhrstadion Sonidero', 'Bochumbia'),
    'Darmstadtica': ('Darmstadt Estática', 'Böllenfalltor a Medias', 'Darmstadt'),
    'Heidi-nheim': ('Heidenheim de los Alpes', 'Voith Con Cabras', 'Heidi'),
    'Holstein Quién': ('Kiel Desconocido', 'Holstein Perdido', 'Holstein'),
    'Dinamo Dresdentista': ('Dresde Sin Caries', 'Rudolf-Harbig Anestesia', 'Dentista'),
    'Karlsruido': ('Karlsruhe Ruidoso', 'Wildpark Escandaloso', 'Karlsruido'),
    'Paris Saint-Gayman': ('París Carísimo', 'Parque de los Príncipes Endeudados', 'PSGay'),
    'Olympique Marsellesa': ('Marsella Cantada', 'Velódromo Sin Bicis', 'Marsellesa'),
    'Olympique Leonés': ('Lyon Rugiente', 'Jaulama Stadium', 'Leonés'),
    'Mónaco Casino': ('Montecarlo', 'Luis II Apuesta Todo', 'Casino'),
    'Lila': ('Lille Morado', 'Pierre Morado', 'Lila'),
    'Lens de Contacto': ('Lens Graduado', 'Bollaert Sin Gafas', 'Lens'),
    'Los Renos': ('Rennes Navideño', 'Roazhon Trineo', 'Renos'),
    'Nice Try': ('Niza Casi', 'Allianz Buen Intento', 'Nice Try'),
    'Estrasbús': ('Estrasburgo Terminal', 'La Meinau Paradero', 'Estrasbús'),
    'Too Loose': ('Toulouse Flojo', 'Stadium Desatornillado', 'Too Loose'),
    'El Otro París': ('París del Fondo', 'Jean-Bouin Prestado', 'Otro París'),
    'Brestido': ('Brest Bien Puesto', 'Francis-Le Blé Planchado', 'Brestido'),
    'San Esteban': ('Saint-Étienne Verde', 'Geoffroy-Guichard Canonizado', 'San Esteban'),
    'Nantes y Después': ('Nantes Puntual', 'La Beaujoire Atrasada', 'Nantes'),
    'Champaña de Reims': ('Reims Burbujeante', 'Auguste-Descorche', 'Champaña'),
    'Metz de Vacaciones': ('Metz Lejos', 'Saint-Symphorien en Chanclas', 'Metz'),
    'Montepelado': ('Montpellier Calvo', 'Mosson Sin Pelo', 'Montepelado'),
    'Estrella Reciclada': ('Saint-Ouen Ecológico', 'Bauer de Segunda Mano', 'Reciclada'),
    'Guingampa': ('Guingamp de Campo', 'Roudourou Rural', 'Guingampa'),
    'Nancy Muñeca': ('Nancy de Juguete', 'Marcel-Picot en Caja', 'Nancy'),
    'So Show': ('Sochaux Espectáculo', 'Bonal Reflectores', 'So Show'),
    'Mostaza de Dijon': ('Dijon Picoso', 'Gaston-Gérard con Pan', 'Mostaza'),
    'Clermont a Pie': ('Clermont Cuesta Arriba', 'Gabriel-Montpied Sin Bus', 'Clermont'),
    'Dunkerque Sin Barcos': ('Dunkerque Varado', 'Marcel-Tribut Encallado', 'Dunkerque'),
    'Al-Hilo': ('Riad del Petróleo', 'Kingdom Arena de Oro', 'Al-Hilo'),
    'Al-Siuuu': ('Riad Celebrando', 'Al-Awwal Park del Siu', 'Al-Siuuu'),
    'Al-Adrenalina': ('Yeda Acelerada', 'Ciudad Deportiva del Infarto', 'Adrenalina'),
    'Al-Alhelí': ('Yeda Florida', 'La Perla Regada', 'Al-Alhelí'),
    'Al-Casino': ('Khobar Apostador', 'Aramco Todo al Rojo', 'Al-Casino'),
    'Al-Diario': ('Diriyah Impresa', 'Portada Stadium', 'Al-Diario'),
    'Al-Champú': ('Riad Perfumada', 'Al-Shabab Sin Lágrimas', 'Al-Champú'),
    'Neón': ('Tabuk Fluorescente', 'La Línea Sin Terminar', 'Neón'),
    'Al-Etiqueta': ('Dammam de Gala', 'Protocolo Arena', 'Etiqueta'),
    'Al-Taburete': ('Buraidah Sentada', 'Ciudad del Banquito', 'Taburete'),
    'Al-Fatal': ('Al-Ahsa Sin Suerte', 'Oasis del Desastre', 'Al-Fatal'),
    'Al-Colegio': ('Saihat Escolar', 'Patio del Recreo', 'Colegio'),
    'Inter Mi Ami': ('Miami Rosada', 'Freedom Selfie Park', 'Mi Ami'),
    'Galaxia Lejana': ('Los Ángeles Muy Lejos', 'Dignity Sports Sable de Luz', 'Galaxia'),
    'Ángeles Caídos': ('Los Ángeles en el Piso', 'BMO Tropezón', 'Caídos'),
    'Chicago en Llamas': ('Chicago Chamuscado', 'Soldier Extintor', 'En Llamas'),
    'Atlanta Desunida': ('Atlanta Peleada', 'Mercedes Cada Uno por Su Lado', 'Desunida'),
    'Seattle Sin Dormir': ('Seattle Desvelada', 'Lumen Café Triple', 'Sin Dormir'),
    'Nueva York Cheesecake': ('Nueva York Horneada', 'Yankee Postre Stadium', 'Cheesecake'),
    'Red Bull Sin Alas': ('Nueva Jersey a Pie', 'Sports Illustrated Sin Fotos', 'Sin Alas'),
    'Orlando Mickey': ('Orlando Mágico', 'Inter&Co Ratonera', 'Mickey'),
    'Toronto Raptado': ('Toronto Secuestrado', 'BMO Rescate Field', 'Raptado'),
    'Vancouver Bajo Cero': ('Vancouver Congelado', 'BC Place Nevera', 'Bajo Cero'),
    'Colón Perdido': ('Columbus Sin Mapa', 'Lower Carabela Field', 'Colón'),
}
ESTILOS = ('anchelottismo', 'flickismo', 'kloppismo', 'cruyffismo', 'artetismo', 'choloismo', 'haramball',
           'dezerbismo', 'fullbackismo')
PAISES_EN = dict(x.split('=') for x in (
    "Albania=Albania;Algeria=Argelia;Angola=Angola;Argentina=Argentina;Armenia=Armenia;Australia=Australia;"
    "Austria=Austria;Belgium=Bélgica;Bosnia and Herzegovina=Bosnia;Brazil=Brasil;Bulgaria=Bulgaria;"
    "Burkina Faso=Burkina Faso;Burundi=Burundi;Cabo Verde=Cabo Verde;Cameroon=Camerún;Canada=Canadá;"
    "Central African Rep.=República Centroafricana;Chile=Chile;Colombia=Colombia;Comoros=Comoras;Congo=Congo;"
    "Costa Rica=Costa Rica;Côte d'Ivoire=Costa de Marfil;Croatia=Croacia;Czechia=Rep. Checa;DR Congo=Congo RD;"
    "Denmark=Dinamarca;Ecuador=Ecuador;Egypt=Egipto;El Salvador=El Salvador;England=Inglaterra;"
    "Equatorial Guinea=Guinea Ecuatorial;Estonia=Estonia;Finland=Finlandia;France=Francia;Gabon=Gabón;"
    "Gambia=Gambia;Georgia=Georgia;Germany=Alemania;Ghana=Ghana;Greece=Grecia;Guatemala=Guatemala;"
    "Guinea=Guinea;Guinea Bissau=Guinea-Bisáu;Haiti=Haití;Honduras=Honduras;Hungary=Hungría;Iceland=Islandia;"
    "Indonesia=Indonesia;Iraq=Irak;Israel=Israel;Italy=Italia;Jamaica=Jamaica;Japan=Japón;Jordan=Jordania;"
    "Kenya=Kenia;Kosovo=Kosovo;Lebanon=Líbano;Liberia=Liberia;Luxembourg=Luxemburgo;Madagascar=Madagascar;"
    "Mali=Mali;Malta=Malta;Mexico=México;Moldova=Moldavia;Montenegro=Montenegro;Morocco=Marruecos;"
    "Netherlands=Países Bajos;New Caledonia=Nueva Caledonia;New Zealand=Nueva Zelanda;Nigeria=Nigeria;"
    "North Macedonia=Macedonia del Norte;Norway=Noruega;Palestine=Palestina;Panama=Panamá;Paraguay=Paraguay;"
    "Peru=Perú;Philippines=Filipinas;Poland=Polonia;Portugal=Portugal;Republic of Ireland=Irlanda;"
    "Republic of Korea=Corea del Sur;Romania=Rumanía;Russia=Rusia;Saudi Arabia=Arabia Saudita;Scotland=Escocia;"
    "Senegal=Senegal;Serbia=Serbia;Sierra Leone=Sierra Leona;Slovakia=Eslovaquia;Slovenia=Eslovenia;"
    "South Africa=Sudáfrica;Spain=España;Suriname=Surinam;Sweden=Suecia;Switzerland=Suiza;Syria=Siria;"
    "Togo=Togo;Trinidad & Tobago=Trinidad y Tobago;Tunisia=Túnez;Türkiye=Turquía;Ukraine=Ucrania;"
    "United States=Estados Unidos;Uruguay=Uruguay;Venezuela=Venezuela;Wales=Gales;Zambia=Zambia;"
    "Northern Ireland=Irlanda del Norte").split(';'))


def carpeta_datos() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    for base in (RAIZ / '.claude' / 'datos', RAIZ.parent.parent / 'datos'):
        if (base / 'ligas').is_dir():
            return base
    sys.exit("No encuentro la carpeta de datos: pásala como argumento.")


def leer_entrada(ruta: Path) -> list:
    """[(club parodia, clave en el json, [nombre real, ...])] en el orden del archivo."""
    clubes = []
    for linea in ruta.read_text(encoding='utf-8').splitlines():
        m = re.match(r'## (.+?) \(.+?\) <(.+?)>', linea)
        if m:
            clubes.append((m.group(1), m.group(2), []))
        elif '|' in linea:
            clubes[-1][2].append(linea.split('|')[0].strip())
    return clubes


def leer_nombres(ruta: Path) -> dict:
    if not ruta.exists():
        return {}
    pares = (l.split('=', 1) for l in ruta.read_text(encoding='utf-8').splitlines()
             if '=' in l and not l.startswith('#'))
    return {a.strip(): b.strip() for a, b in pares if b.strip()}


def rasgos(once: list) -> dict:
    """Un rasgo para la figura de cada oficio entre los once mejores: {índice: rasgo}."""
    res = {}
    for rasgo, puestos in (('rustico', ('DFC',)), ('regateador', ('EI', 'ED', 'MI', 'MD', 'MCO')),
                           ('pulmon_de_hierro', ('MC', 'MCD', 'LD', 'LI'))):
        for i, j in once:
            if desde_codigo(j['pos']) in puestos and i not in res:
                res[i] = rasgo
                break
    veteranos = [x for x in once if x[0] not in res]
    if veteranos:
        res[max(veteranos, key=lambda x: x[1]['edad'])[0]] = 'lider'
    return res


def generar(datos: Path) -> int:
    faltan_total = 0
    vistos: dict = {}
    for liga, (tipo, division, id_base, base_estrellas, paso) in LIGAS.items():
        reales = json.loads((datos / 'ligas' / f'{liga}.json').read_text(encoding='utf-8'))
        nombres = leer_nombres(datos / 'nombres' / f'{liga}.txt')
        faltan, total, bloques = 0, 0, []
        for n_club, (club, clave, elegidos) in enumerate(leer_entrada(datos / 'nombres' / f'{liga}-entrada.txt')):
            por_nombre = {j['nombre']: j for j in reales[clave]}
            plantel = [por_nombre[n] for n in elegidos]
            once = sorted(enumerate(plantel), key=lambda x: -x[1]['media'])[:11]
            media = sum(j['media'] for _i, j in once) / len(once)
            estrellas = round(min(ESTRELLAS_MAX, max(ESTRELLAS_MIN, (media - base_estrellas) / paso)), 1)
            con_rasgo = rasgos(once)
            ciudad, estadio, corto = CLUBES[club]
            filas = []
            for i, j in enumerate(plantel):
                total += 1
                parodia = nombres.get(j['nombre'])
                if not parodia:
                    faltan, parodia = faltan + 1, j['nombre']
                nombre, _, apellido = parodia.partition(' ')
                if not apellido:                          # apodo de una palabra: va de apellido
                    nombre, apellido = '', nombre
                vistos.setdefault(parodia, []).append(club)
                linea = PUESTOS[desde_codigo(j['pos'])][1]
                filas.append(f"            {(nombre, apellido, linea, j['media'], con_rasgo.get(i), j['edad'], j['pos'], j['potencial'], PAISES_EN[j['pais']])!r},")
            bloques.append(f"    {club!r}: {{\n        'ciudad': {ciudad!r}, 'estadio': {estadio!r}, 'corto': {corto!r},\n"
                           f"        'estrellas': {estrellas}, 'estilo_dt': {ESTILOS[(n_club * 2) % len(ESTILOS)]!r},\n"
                           f"        'jugadores': [\n" + '\n'.join(filas) + "\n        ],\n    },")
        (RAIZ / 'alpha_football' / 'data' / f'{liga}.py').write_text(
            f"# -*- coding: utf-8 -*-\n\"\"\"GENERADO por herramientas/generar_ligas.py: no editar a mano.\"\"\"\n"
            f"from alpha_football.data.liga_generada import construir_liga\n\n"
            f"DATOS = {{\n" + '\n'.join(bloques) + "\n}\n\n\n"
            f"def get_liga():\n    return construir_liga({tipo!r}, {division}, DATOS, {id_base})\n", encoding='utf-8')
        print(f"{liga}: {len(bloques)} clubes, {total} jugadores, faltan {faltan} nombres de parodia")
        faltan_total += faltan
    repetidos = {n: c for n, c in vistos.items() if len(c) > 1}
    if repetidos:
        print(f"OJO, {len(repetidos)} nombres repetidos (la partida les pone otro nombre): {repetidos}")
    print(f"Faltan en total {faltan_total} nombres de parodia.")
    return faltan_total


if __name__ == '__main__':
    generar(carpeta_datos())
