# -*- coding: utf-8 -*-
"""
v3.1.0: clásicos reales por liga. Cada par = (fragmento del nombre del club, fragmento del rival),
en minúsculas, para reconocer las parodias. El primer par que menciona a un club define su rival principal
(editable en el editor). Un partido es clásico si CUALQUIERA de los dos tiene al otro de rival o si la lista los
empareja: un club puede tener varios clásicos, y valen también en partidas ya empezadas.
"""
from __future__ import annotations

from functools import lru_cache

CLASICOS = [
    ('real vardrid', 'farcelona'), ('patetico', 'real vardrid'), ('flaco de bilbao', 'suciedad'),
    ('gordona', 'farcelona'),
    ('city rojo', 'billete'), ('higado', 'city rojo'), ('pechofrio', 'spurs'), ('chelsea', 'pechofrio'),
    ('flamenguito', 'flumando'), ('palmerinha', 'don pablo'), ('botaagua', 'flamenguito'),
    ('boca grande', 'river au'), ('desindependiente', 'corriendo'), ('san lorenzont', 'boca grande'),
    ('talleres', 'belgrano'),
    ('pobres vagos', 'chanda fe'), ('aberica', 'deportivo casi'), ('narconal', 'junior daddy'),
    # v3.7.0 Europa: ligas de 12 (Premier, LaLiga, Serie A y sus 2ª).
    ('athletic de bilbao', 'suciedad'),
    ('manque pierda', 'sin monchi'), ('oxidado', 'sin estadio'), ('celta de viejo', 'depor tivo'),
    ('caramelo', 'higado'), ('petrodolar', 'sunderland'), ('algoritmo', 'palacete'),
    ('inter de milan', 'milan abuelo'), ('piamonte', 'inter de milan'), ('granate triste', 'piamonte'),
    ('imperio caido', 'aguila calva'), ('pizzeria', 'imperio caido'), ('violeta marchita', 'mortadela'),
    ('pesto', 'sampdoria'), ('tractorista', 'canarito'),
    # v3.7.0 Sudamérica A: ligas de 12 (Brasil, Argentina, BetPlay y sus 2ª).
    ('corinchados', 'palmerinha'), ('colorado desteñido', 'gremiont'),
    ('galo cansado', 'cruzeiro endeudado'), ('vasco da goma', 'flamenguito'), ('furacão', 'coxa branca'),
    ('huracán brisa', 'san lorenzont'), ('rosario canalla', 'newells'), ('chacarita', 'atlanta bohemio'),
    ('vélez sarsfall', 'ferro carril'),
    ('montaña rusa', 'narconal'), ('matecaña', 'once faldas'), ('leopardos', 'cúcuta motilón'),
    ('huila opita', 'llorima'), ('patriotas sin patria', 'chicó'),
    ('ceará sin cera', 'fortaleza de naipes'), ('torito de mataderos', 'deportivo morrón'),
    # v3.7.0 Uruguay/Ecuador: ligas de 12 (Liga AUF, LigaPro y sus 2ª).
    ('penarol roto', 'nacionall'), ('defensor esporting', 'danubio seco'),
    ('wanderers perdidos', 'river platita'), ('liverpul uruguayo', 'cerro bajo'),
    ('rampla juniors', 'cerro bajo'), ('villa espanola', 'central espanol'),
    ('barcelona falso', 'emelec sin luz'), ('liga de quito rota', 'el nacional importado'),
    ('independiente del valle', 'liga de quito rota'), ('aucas ausentes', 'universidad catolica atea'),
    ('tecnico universitario', 'macara macarena'), ('mushuc ruina', 'tecnico universitario'),
    ('cumbaya bailongo', 'independiente juniors'), ('9 de octubre', 'guayaquil city'),
    # Alemania, Francia, Arabia y MLS
    ('bayerna', 'dormund'), ('schalke cero', 'dormund'), ('hamburguesa', 'bremen'), ('sankt pirata', 'hannover 69'),
    ('nuremberguer', 'kaiser chucrut'), ('saint-gayman', 'marsellesa'), ('olympique leon', 'san esteban'),
    ('al-hilo', 'al-siuuu'), ('al-adrenalina', 'al-alhelí'), ('galaxia lejana', 'ángeles caídos'),
    ('nueva york cheesecake', 'red bull sin alas'), ('inter mi ami', 'orlando mickey'),
    # v0.6.0.3: más derbis y rivalidades de región. Van al final: no cambian el rival principal de quien ya tenía.
    # Inglaterra
    ('pechofrio', 'city rojo'), ('chelsea', 'spurs'), ('billete', 'higado'), ('villano', 'deforestado'),
    ('villano', 'bromista'), ('deforestado', 'milagrito'), ('milagrito', 'bromista'), ('leeds', 'city rojo'),
    ('leeds', 'sheffield united'), ('leeds', 'burnley'), ('sunderland', 'middlesbrough'), ('petrodolar', 'middlesbrough'),
    ('bromista', 'hollywood'), ('towner', 'tractorista'), ('santitos', 'algoritmo'),
    # España
    ('patetico', 'farcelona'), ('flaco de bilbao', 'real vardrid'), ('vallecansado', 'patetico'),
    ('pepinero', 'vallecansado'), ('acelerado', 'fabada'), ('depor tivo', 'fabada'), ('graná cf', 'almeríaso'),
    ('boqueron', 'graná cf'), ('boqueron', 'almeríaso'), ('chirigota', 'boqueron'), ('eibar', 'suciedad'),
    ('eibar', 'acelerado'), ('zaragozo', 'fenomeno'), ('pepinero', 'fenomeno'), ('palma-hand', 'chirigota'),
    # Italia
    ('piamonte', 'milan abuelo'), ('pizzeria', 'piamonte'), ('violeta marchita', 'piamonte'), ('aguila calva', 'pizzeria'),
    ('pesto', 'milan abuelo'), ('diosa cansada', 'inter de milan'), ('diosa cansada', 'lago rico'),
    ('sin mancini', 'picante'), ('inundada', 'doctorado'), ('palermo', 'focaccia'), ('catanzaro', 'focaccia'),
    ('frosinone', 'palermo'), ('cenita', 'balsamico'), ('empolvado', 'picante'), ('empolvado', 'violeta marchita'),
    ('pit stop', 'balsamico'), ('pit stop', 'lago rico'),
    # Colombia
    ('pobres vagos', 'narconal'), ('aberica', 'narconal'), ('deportivo casi', 'narconal'), ('pobres vagos', 'aberica'),
    ('chanda fe', 'llorima'), ('leopardos', 'chanda fe'), ('volcánico', 'deportivo casi'),
    ('equidad', 'fortaleza sin título'), ('bogotá fc', 'equidad'), ('bogotá fc', 'fortaleza sin título'),
    ('cartagenero', 'valledupar'), ('cartagenero', 'junior daddy'), ('cúcuta motilón', 'santander sin real'),
    ('quindío', 'leones del valle'), ('quindío', 'matecaña'),
    # Brasil
    ('corinchados', 'don pablo'), ('palmerinha', 'flamenguito'), ('flamenguito', 'galo cansado'),
    ('flumando', 'vasco da goma'), ('flumando', 'botaagua'), ('botaagua', 'vasco da goma'), ('santos dumont', 'corinchados'),
    ('santos dumont', 'palmerinha'), ('santos dumont', 'don pablo'), ('bahía citizen', 'sin arrecife'),
    ('sin arrecife', 'santos dumont'), ('sin arrecife', 'ceará sin cera'), ('sin arrecife', 'fortaleza de naipes'),
    ('avaí', 'chapecoense'), ('avaí', 'tigre carbonizado'), ('chapecoense', 'tigre carbonizado'), ('jubilada', 'gremiont'),
    ('jubilada', 'chapecoense'), ('coelho', 'cruzeiro'), ('coelho', 'galo cansado'), ('goiás', 'coelho'),
    # Argentina
    ('boca grande', 'corriendo'), ('boca grande', 'desindependiente'), ('river au', 'corriendo'),
    ('river au', 'desindependiente'), ('river au', 'san lorenzont'), ('corriendo', 'san lorenzont'),
    ('juniorsitos', 'vélez sarsfall'), ('lanús', 'desindependiente'), ('pincharratas', 'lanús'),
    ('tallarines', 'rosario canalla'), ('tigre de victoria', 'chacarita'), ('torito de mataderos', 'ferro carril'),
    ('sabalero', 'newells'), ('belgrano', 'tucumano'), ('godoy', 'tucumano'), ('quilmes', 'deportivo morrón'),
    # Uruguay
    ('peñaroloso', 'nacionall'), ('penarol roto', 'defensor esporting'), ('nacionall', 'defensor esporting'),
    ('nacionall', 'wanderers perdidos'), ('cerro largo', 'boston rivera'), ('racing sin frenos', 'river platita'),
    ('racing sin frenos', 'piedritas'), ('mal donado', 'atenas sin olimpo'), ('tacuarembomba', 'cerro largo'),
    ('tacuarembomba', 'mal donado'), ('fenix', 'uruguay montevideo'), ('fenix', 'rampla juniors'),
    ('colon irritable', 'albion'), ('rentistas', 'sud america'),
    # Ecuador
    ('barcelona falso', 'liga de quito rota'), ('emelec sin luz', 'liga de quito rota'),
    ('liga de quito rota', 'aucas ausentes'), ('aucas ausentes', 'el nacional importado'),
    ('el nacional importado', 'catolica atea'), ('cuenca seca', 'orense'), ('delfin varado', 'emelec sin luz'),
    ('delfin varado', 'orense'), ('gualaceo', 'cuenca seca'), ('gualaceo', 'olmedo'), ('olmedo', 'macara macarena'),
    ('chacaritas', 'macara macarena'), ('buhos', '9 de octubre'), ('buhos', 'guayaquil city'),
    ('vargas torres', '9 de octubre'), ('imbabura', 'san antonio'),
    # Copas de Europa
    ('amsterdamnada', 'feyenoord'), ('amsterdamnada', 'eindhofen'), ('eindhofen', 'feyenoord'), ('benfica', 'puerto fc'),
    ('benfica', 'sin gyokeres'), ('puerto fc', 'sin gyokeres'),
    # Alemania
    ('colonia perfume', 'mönchen-trabalenguas'), ('colonia perfume', 'neverkusen'), ('mönchen-trabalenguas', 'bayerna'),
    ('stuttgarra', 'bayerna'), ('te da alas', 'dormund'), ('unión sin muro', 'berlina rellena'),
    ('unión sin muro', 'te da alas'), ('salchicha de frankfurt', 'darmstadtica'), ('salchicha de frankfurt', 'stuttgarra'),
    ('hamburguesa', 'sankt pirata'), ('bremen', 'hannover 69'), ('bochumbia', 'schalke cero'), ('bochumbia', 'dormund'),
    ('lobos de wolfsburgo', 'hannover 69'), ('holstein', 'sankt pirata'), ('kaiser chucrut', 'karlsruido'),
    ('stuttgarra', 'karlsruido'), ('darmstadtica', 'kaiser chucrut'), ('heidi-nheim', 'nuremberguer'),
    ('berlina rellena', 'dresdentista'),
    # Francia
    ('saint-gayman', 'el otro parís'), ('lila', 'lens de contacto'), ('olympique leon', 'marsellesa'),
    ('mónaco casino', 'nice try'), ('marsellesa', 'nice try'), ('los renos', 'brestido'), ('too loose', 'marsellesa'),
    ('estrasbús', 'metz de vacaciones'), ('estrasbús', 'lens de contacto'), ('nantes', 'los renos'), ('nantes', 'guingampa'),
    ('guingampa', 'brestido'), ('metz de vacaciones', 'nancy muñeca'), ('champaña', 'mostaza'), ('so show', 'mostaza'),
    ('clermont', 'san esteban'), ('montepelado', 'clermont'), ('dunkerque', 'lila'), ('dunkerque', 'champaña'),
    ('estrella reciclada', 'el otro parís'), ('estrella reciclada', 'champaña'),
    # Arabia y MLS
    ('al-hilo', 'al-adrenalina'), ('al-siuuu', 'al-adrenalina'), ('al-hilo', 'al-alhelí'), ('al-champú', 'al-hilo'),
    ('al-champú', 'al-siuuu'), ('al-casino', 'al-etiqueta'), ('al-fatal', 'al-casino'), ('al-colegio', 'al-etiqueta'),
    ('al-diario', 'al-champú'), ('al-taburete', 'neón'), ('atlanta desunida', 'orlando mickey'),
    ('atlanta desunida', 'inter mi ami'), ('seattle sin dormir', 'vancouver'), ('seattle sin dormir', 'ángeles caídos'),
    ('toronto raptado', 'colón perdido'), ('chicago en llamas', 'colón perdido'),
]


def _buscar(equipos: list, fragmento: str):
    return next((e for e in equipos if fragmento in _fabrica(e).lower()), None)


def _fabrica(e) -> str:
    return str(getattr(e, 'nombre_original', '') or getattr(e, 'nombre', ''))


def _propios(e) -> bool:
    return bool((getattr(e, 'extras', None) or {}).get('clasicos'))


def _lista(e) -> list:
    return [getattr(e, 'rival', ''), *(getattr(e, 'rivales_extra', None) or ())]


def asignar_rivales(equipos: list) -> None:
    for eq in equipos:
        if getattr(eq, 'rival', ''):
            continue
        if _propios(eq):                     # el editor le dejó sus clásicos (quizá ninguno)
            continue
        nombre = _fabrica(eq).lower()
        for a, b in CLASICOS:
            otro = b if a in nombre else a if b in nombre else None
            rival = _buscar(equipos, otro) if otro else None
            if rival is not None and rival is not eq and not _propios(rival):
                eq.rival = rival.nombre
                break


@lru_cache(maxsize=8192)
def _emparejados(na: str, nb: str) -> bool:
    na, nb = na.lower(), nb.lower()
    return na != nb and any((a in na and b in nb) or (a in nb and b in na) for a, b in CLASICOS)


def es_clasico(a, b) -> bool:
    na, nb = getattr(a, 'nombre', None), getattr(b, 'nombre', None)
    if not (na and nb):
        return False
    de_a, de_b = {nb, _fabrica(b)} & set(_lista(a)), {na, _fabrica(a)} & set(_lista(b))
    if de_a or de_b:
        return True
    if _propios(a) or _propios(b):           # los del editor reemplazan a los de la tabla
        return False
    return _emparejados(_fabrica(a), _fabrica(b))
