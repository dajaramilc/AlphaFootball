# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA CHARLA DE VESTUARIO
En los partidos importantes, antes de salir y en el descanso, el técnico elige un tono. Cada jugador lo toma según cómo va el partido, su
ánimo y su carácter: sube o baja su moral, y el equipo ataca o defiende un poco mejor (o peor) durante un rato.

- TONOS: calmar, exigir, motivar.
- es_grande(estado, local, visitante, modo): ¿este partido merece charla? (clásicos, enemigos y MOTIVOS_GRANDES)
- elegir_frases(estado, …): qué se puede decir hoy; no repite hasta agotar lo que hay (textos en data/charlas.py).
- dar(estado, ctx, lado, tono, momento, dif, favorito, minuto): la aplica al partido y cuenta qué pasó.
Repetir siempre el mismo tono cansa (datos_carrera['charlas']). Sin pygame.

Charla final (al pitazo, con el descenso encima): situacion_descenso dice si toca y cuál; dar_final la aplica a la moral.
"""
from __future__ import annotations

import logging
import random
import zlib
from typing import Optional

from alpha_football import capitan as K
from alpha_football.data import charlas as TX

logger = logging.getLogger(__name__)

TONOS = ('calmar', 'exigir', 'motivar')
NOMBRE = {'calmar': "Calmar", 'exigir': "Exigir", 'motivar': "Motivar"}
PARA_QUE = {'calmar': "Baja los nervios. El equipo se ordena atrás.",
            'exigir': "Aprieta a los que pueden más. Al que viene bajo de ánimo le cae mal.",
            'motivar': "Los levanta. El equipo sale a buscarlo."}
MINUTOS = 25                    # cuánto se nota en la cancha
TOPE_EFECTO = .06               # ±6 % como mucho
POR_PUNTO = .02                 # cada punto de reacción media del equipo
MORAL_MAX = 5
CANSA = 3                       # desde cuántas seguidas con el mismo tono pierde fuerza
MOTIVOS_GRANDES = {'copa_final', 'copa_semi', 'clasico', 'titulo', 'titulo_cerca', 'descenso', 'vuelta_remontada', 'vuelta_ventaja',
                   'vuelta_igualada', 'grupos_milagro', 'rival_directo'}

# qué tan bien cae cada tono en cada situación (en puntos de moral)
_CAE = {'previa_favorito': {'calmar': 0, 'exigir': 2, 'motivar': 1}, 'previa': {'calmar': 1, 'exigir': 0, 'motivar': 2},
        'previa_chico': {'calmar': 2, 'exigir': -1, 'motivar': 3},
        'ganando_facil': {'calmar': 1, 'exigir': 2, 'motivar': 0}, 'ganando': {'calmar': 2, 'exigir': 1, 'motivar': 1},
        'empate_favorito': {'calmar': 0, 'exigir': 2, 'motivar': 1}, 'empate': {'calmar': 1, 'exigir': 0, 'motivar': 2},
        'perdiendo_favorito': {'calmar': -1, 'exigir': 3, 'motivar': 1}, 'perdiendo': {'calmar': 1, 'exigir': 0, 'motivar': 3},
        'goleados_favorito': {'calmar': 0, 'exigir': 2, 'motivar': 0}, 'goleados': {'calmar': 2, 'exigir': -2, 'motivar': 1}}


def _datos(estado: dict) -> dict:
    if estado.get('match_mode') == 'amistoso':                # un amistoso no deja huella en la carrera
        return {'ultimos': []}
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    d = dc.get('charlas')
    if not isinstance(d, dict):
        d = dc['charlas'] = {}
    d.setdefault('ultimos', [])
    return d


def es_grande(estado: dict, local, visitante, modo: str) -> bool:
    if modo == 'amistoso' or local is None or visitante is None:
        return False
    try:
        from alpha_football import prensa, rivalidades
        return bool(rivalidades.tipo(estado, local, visitante)) or prensa.motivo_partido(estado, local, visitante, modo) in MOTIVOS_GRANDES
    except Exception as e:
        logger.error(f"charla: no se pudo saber si el partido es grande: {e}")
        return False


def favorito(yo, rival) -> int:
    """1 si eres claramente mejor, -1 si es claramente mejor el rival, 0 si están parejos."""
    try:
        from alpha_football.market import nivel_club
        d = nivel_club(yo) - nivel_club(rival)
        return 1 if d >= 3 else -1 if d <= -3 else 0
    except Exception as e:
        logger.error(f"charla: no se pudo comparar a los equipos: {e}")
        return 0


def grupo(momento: str, dif: int) -> str:
    """De qué se habla: 'previa', 'ganando', 'empate' o 'perdiendo'."""
    return 'previa' if momento == 'previa' else 'ganando' if dif > 0 else 'perdiendo' if dif < 0 else 'empate'


def situacion(momento: str, dif: int, fav: int) -> str:
    if momento == 'previa':
        return {1: 'previa_favorito', 0: 'previa', -1: 'previa_chico'}[fav]
    if dif > 0:
        return 'ganando_facil' if dif >= 2 else 'ganando'
    base = 'empate' if dif == 0 else 'perdiendo' if dif == -1 else 'goleados'
    return base + ('_favorito' if fav == 1 else '')


CONTEXTO_DE = {'copa_final': 'final', 'copa_semi': 'semi', 'clasico': 'clasico', 'titulo': 'titulo', 'titulo_cerca': 'titulo',
               'descenso': 'descenso', 'vuelta_remontada': 'remontada'}
TOPE_OIDAS = 400                 # frases que se recuerdan (las más viejas vuelven a servir)
DEL_CASO = .6                    # de cada diez, seis hablan de lo que se juega hoy (si hay)


def contextos(estado: dict, local, visitante, modo: str) -> list:
    """De qué se puede hablar en este partido: 'final', 'clasico', 'casa', 'racha_mala'…"""
    try:
        from alpha_football import prensa, rivalidades
        motivo = prensa.motivo_partido(estado, local, visitante, modo)
        salen = [CONTEXTO_DE[motivo]] if motivo in CONTEXTO_DE else []
        if 'clasico' not in salen and rivalidades.tipo(estado, local, visitante) == 'clasico':
            salen.append('clasico')
        if motivo != 'copa_final':
            salen.append('casa' if getattr(local, 'id', None) == getattr(estado.get('mi_equipo'), 'id', -1) else 'visita')
        racha = prensa.contexto(estado, local, visitante, modo)
        if racha.get('racha', 0) >= prensa.RACHA_BUENA:
            salen.append('racha_buena')
        elif racha.get('derrotas', 0) >= prensa.RACHA_MALA or racha.get('sin_ganar', 0) >= prensa.SIN_GANAR:
            salen.append('racha_mala')
        return salen
    except Exception as e:
        logger.error(f"charla: no se pudo ver de qué hablar: {e}")
        return []


def _segun_marcador(momento: str, dif: int, fav: int) -> list:
    if momento == 'previa':
        return {1: ['favorito'], -1: ['chico']}.get(fav, [])
    salen = ['goleando'] if dif >= 2 else ['goleados'] if dif <= -2 else []
    if fav == 1 and -2 < dif <= 0:
        salen.append('favorito_atascado')
    elif fav == -1 and dif >= 0:
        salen.append('chico_aguanta')
    return salen


def _id(t: str) -> str:
    return f"{zlib.crc32(t.encode()):08x}"


def elegir_frases(estado: dict, momento: str, dif: int = 0, fav: int = 0, de_que: list = (), rival: str = '',
                  rng: Optional[random.Random] = None) -> dict:
    """{tono: frase} para esta charla. Prefiere las que nadie ha oído; si ya se oyeron todas, la más vieja."""
    azar, d = rng or random, _datos(estado)
    oidas = [x for x in d.get('oidas') or [] if isinstance(x, str)]
    orden = {x: i for i, x in enumerate(oidas)}
    segun = TX.SEGUN['previa' if momento == 'previa' else 'descanso']
    salida = {}
    for tono in TONOS:
        siempre = list(TX.FRASES[grupo(momento, dif)][tono])
        caso = [f for k in dict.fromkeys(list(de_que) + _segun_marcador(momento, dif, fav)) for f in segun.get(k, {}).get(tono, ())
                if rival or '{rival}' not in f]
        bolsas = [caso, siempre] if azar.random() < DEL_CASO else [siempre, caso]
        nuevas = next((n for n in ([f for f in b if _id(f) not in orden] for b in bolsas) if n), None)
        t = azar.choice(nuevas) if nuevas else min(siempre + caso, key=lambda f: orden[_id(f)])
        salida[tono] = t.replace('{rival}', rival)
        oidas = [x for x in oidas if x != _id(t)] + [_id(t)]
    d['oidas'] = oidas[-TOPE_OIDAS:]
    return salida


def caracter(j) -> str:
    """El tono que prefiere: sale de quién es, no cambia nunca."""
    return TONOS[zlib.crc32(f"charla|{getattr(j, 'nombre', '')}|{getattr(j, 'apellido', '')}".encode()) % 3]


def reaccion(j, tono: str, sit: str, cansado: bool = False, rng: Optional[random.Random] = None) -> int:
    """Los puntos de moral que le suma o le quita (-5 a 5)."""
    r = _CAE[sit][tono]
    moral, mental = int(getattr(j, 'moral', 70) or 70), int(getattr(j, 'mental', 65) or 65)
    r += 2 if caracter(j) == tono else 0
    if tono == 'exigir':
        r += -3 if moral < 45 else 1 if mental >= 78 else 0
    elif tono == 'calmar':
        r += 1 if int(getattr(j, 'edad', 25) or 25) <= 21 or moral < 45 else 0
    elif moral >= 90:                                         # ya viene por las nubes
        r -= 1
    if cansado:
        r -= 2
    r += (rng or random).choice((-1, 0, 0, 1))
    return max(-MORAL_MAX, min(MORAL_MAX, r))


def cansa(estado: dict, tono: str) -> bool:
    ultimos = _datos(estado)['ultimos'][-CANSA:]
    return len(ultimos) == CANSA and all(t == tono for t in ultimos)


def _con_capitan(estado: dict, once: list, j, r: int) -> int:
    """El capitán traduce la charla: uno de rango 4 suaviza lo que cayó mal, un ALPHA además contagia; uno que queda corto le quita fuerza."""
    from alpha_football import capitan as K
    mi = estado.get('mi_equipo')
    cap = K.de(mi) if mi is not None and any(x is j for x in mi.jugadores) else None
    if cap is None or cap is j or not any(x is cap for x in once):
        return r
    if r < 0:
        return min(0, r + max(0, K.rango(cap) - 3))
    if r > 0 and K.rango(cap) == K.ALPHA:
        return min(MORAL_MAX, r + 1)
    return max(0, r - 1) if K.falta(estado, cap) >= 2 else r


def dar(estado: dict, ctx, lado: str, tono: str, momento: str, dif: int = 0, fav: int = 0, minuto: int = 0,
        rng: Optional[random.Random] = None) -> dict:
    """Aplica la charla. Devuelve {'tono', 'reacciones': [(jugador, puntos)], 'media', 'texto', 'factor', 'efecto'}."""
    from alpha_football.partido_ctx import clave
    sit, cansado = situacion(momento, dif, fav), cansa(estado, tono)
    lista = [(j, _con_capitan(estado, ctx.en_cancha[lado], j, reaccion(j, tono, sit, cansado, rng))) for j in ctx.en_cancha.get(lado, [])]
    media = sum(r for _j, r in lista) / max(1, len(lista))
    for j, r in lista:
        if r:
            ctx.moral[clave(j)] = ctx.moral.get(clave(j), 0) + r
    f = max(-TOPE_EFECTO, min(TOPE_EFECTO, media * POR_PUNTO))
    donde = {'calmar': ('defensa',), 'motivar': ('ataque',), 'exigir': ('ataque', 'defensa')}[tono]
    parte = f / len(donde)
    if abs(f) >= .005:
        ctx.efectos += [(lado, d, 1 + parte, minuto + MINUTOS) for d in donde]
    d = _datos(estado)
    d['ultimos'] = (d['ultimos'] + [tono])[-CANSA:]
    if abs(f) < .005:
        efecto = "En la cancha no se nota."
    else:
        efecto = f"{' y '.join(donde).capitalize()} {parte * 100:+.0f} % durante {MINUTOS} minutos.".replace('+0 %', 'apenas mejor').replace('-0 %', 'apenas peor')
    texto = (rng or random).choice(TX.BALANCE['memoria' if cansado and media < 2 else 'volcan' if media >= 3 else 'bien' if media >= 1
                                              else 'tibio' if media > -1 else 'mal'])
    return {'tono': tono, 'reacciones': sorted(lista, key=lambda x: -x[1]), 'media': media, 'texto': texto, 'factor': 1 + f, 'efecto': efecto}


def previa(estado: dict, lado: str, once: list, tono: str, fav: int, rng: Optional[random.Random] = None) -> dict:
    """La charla antes de salir: todavía no hay partido, así que queda guardada hasta `aplicar_previa`."""
    from types import SimpleNamespace
    ctx = SimpleNamespace(en_cancha={lado: list(once)}, moral={}, efectos=[])
    r = dar(estado, ctx, lado, tono, 'previa', 0, fav, 0, rng)
    estado['charla_previa'] = {'moral': ctx.moral, 'efectos': ctx.efectos}
    return r


def aplicar_previa(estado: dict, ctx) -> None:
    """Le pasa al partido lo que dejó la charla de antes de salir (una sola vez)."""
    d = estado.pop('charla_previa', None)
    if d and ctx is not None:
        for k, v in d['moral'].items():
            ctx.moral[k] = ctx.moral.get(k, 0) + v
        ctx.efectos += d['efectos']


def que_dijo(j, tono: str, r: int, n: int = 0) -> str:
    """`n` reparte las variantes entre los jugadores."""
    if tono in FINALES:
        return (FINALES[tono][3] if r > 0 else FINALES[tono][4] if r < 0 else _IGUAL)[n % 3]
    fs = TX.GUSTA[tono] if r > 0 else TX.MOLESTA[tono] if r < 0 else TX.IGUAL
    return fs[n % len(fs)]


# ════════════════════════════════════════════════════════════ al pitazo, con el descenso encima
CADA_PELIGRO = 3                 # jornadas entre dos charlas de 'peligro'
TOPE_FINAL = 4                   # puntos de moral por jugador
TITULO_FINAL = {'peligro': "Con el agua al cuello", 'ultima': "La última bala", 'salvado': "¡Nos quedamos!",
                'descendido': "Se consumó el descenso"}
OPCIONES_FINAL = {'peligro': ('cara', 'bronca', 'gente', 'telefonos'), 'ultima': ('capitan', 'silencio', 'calculadora', 'familia'),
                  'salvado': ('abrazo', 'asado', 'jamas', 'utilero'), 'descendido': ('cara', 'llora', 'regreso', 'silencio')}
_IGUAL = ("ni fu ni fa", "se encogió de hombros", "miró el techo")
# opción: (nombre, para qué, gesto, tres formas de que le guste, tres de que le moleste)
FINALES = {
    'cara': ("Dar la cara", "La culpa es tuya. Alivia al grupo; al líder no siempre le basta.", 'calmar',
             ("se sintió respaldado", "agradeció el escudo", "le creyó de corazón"),
             ("quería otra cosa", "dice que no basta", "lo vio puro teatro")),
    'bronca': ("Bronca de vestuario", "Gritos y una botella volando. Despierta o rompe.", 'exigir',
             ("se picó el orgullo", "apretó los dientes", "quiere revancha ya"),
             ("se quedó dolido", "le devolvió la mirada", "esquivó la botella")),
    'gente': ("La gente que viajó", "Les hablas de la hinchada. Pega más en los que jugaron.", 'motivar',
             ("se le erizó la piel", "pensó en la curva", "quiere pagarles"),
             ("le pesó la camiseta", "le dio más miedo", "no vio a esa gente")),
    'telefonos': ("Apagar los teléfonos", "Nada de redes ni prensa. Los jóvenes lo sufren.", 'calmar',
             ("agradeció el silencio", "por fin va a dormir", "entregó el cargador"),
             ("ya lo había posteado", "escondió el segundo", "tiembla sin señal")),
    'capitan': ("La palabra al capitán", "Hablan ellos. Funciona si hay líderes.", 'calmar',
             ("le creyó al capitán", "chocó la cinta", "se sumó al grito"),
             ("no le compró el discurso", "bostezó con respeto", "quería ser capitán")),
    'silencio': ("Silencio", "No dices nada. A veces es lo más fuerte; a veces, lo más frío.", 'calmar',
             ("entendió sin palabras", "asintió despacio", "lo pensó de verdad"),
             ("se sintió solo", "creyó que dormía", "esperaba una orden")),
    'calculadora': ("Nada de calculadora", "Prohibido sacar cuentas: se gana y ya.", 'exigir',
             ("se quitó un peso", "solo piensa en ganar", "soltó la tabla"),
             ("ya había sacado cuentas", "siguió sumando", "se enredó más")),
    'familia': ("Videos de casa", "Las familias en la pantalla. Lágrimas seguras, efecto no tanto.", 'motivar',
             ("juega por los suyos", "lloró con disimulo", "llamó a su mamá"),
             ("se puso más nervioso", "no le mandaron video", "sufrió por la pijama")),
    'abrazo': ("Abrazo de todos", "Todos al centro, hasta el que no jugó.", 'motivar',
             ("se sintió parte", "apretó bien fuerte", "no suelta a nadie"),
             ("se sintió de utilería", "le tocó el sudado", "huyó del montón")),
    'asado': ("Yo invito el asado", "Carne y música. Los profesionales miran la báscula.", 'motivar',
             ("ya pidió chorizo", "se ofrece de parrillero", "lleva la música"),
             ("está a dieta y amargado", "es vegetariano", "quería irse a casa")),
    'jamas': ("Que no se repita", "Aguafiestas útil: hoy se celebra, mañana se cambia.", 'exigir',
             ("tomó nota", "se puso serio", "promete cumplir"),
             ("quería celebrar en paz", "rodó los ojos", "ya estaba en la fiesta")),
    'utilero': ("Mantear al utilero", "El héroe es el de las medias. Risas, y algún celoso.", 'motivar',
             ("se muere de la risa", "ayudó a levantarlo", "pide otra vuelta"),
             ("quería ser el manteado", "sigue sin sus medias", "teme por las llaves")),
    'llora': ("Abrazar al que llora", "Primero las personas. El que no llora se impacienta.", 'calmar',
             ("lo agradeció de verdad", "prestó el hombro", "respiró mejor"),
             ("no estaba para abrazos", "quiere irse ya", "se secó solo")),
    'regreso': ("Prometer el regreso", "El año que viene se vuelve. No todos piensan quedarse.", 'motivar',
             ("se queda para volver", "juró sobre el escudo", "ya piensa en subir"),
             ("ya llama a su agente", "mira ofertas", "no promete nada")),
}
# cómo pega: puntos según el resultado (ganó, empató, perdió), ajustes por quién es y probabilidad de que salga al revés
_PEGA = {'cara': ((0, 1, 2), {'joven': 1, 'lider': -1, 'polemico': 1}, .10),
         'bronca': ((-2, 0, 2), {'profesional': 1, 'lider': 1, 'joven': -2, 'polemico': -2, 'sin_jugar': -1}, .25),
         'gente': ((1, 2, 1), {'jugo': 1, 'mercenario': -2, 'sin_jugar': -1}, .15),
         'telefonos': ((0, 1, 2), {'veterano': 1, 'joven': -2, 'profesional': 1, 'polemico': -1}, .12),
         'capitan': ((2, 1, 1), {'lider': 1, 'veterano': 1, 'polemico': -1, 'sin_lider': -2}, .18),
         'silencio': ((-1, 0, 1), {'veterano': 2, 'profesional': 1, 'joven': -1}, .15),
         'calculadora': ((1, 1, 1), {'joven': 1, 'profesional': 1, 'veterano': -1}, .20),
         'familia': ((0, 1, 2), {'joven': 1, 'veterano': 1, 'mercenario': -2, 'jugo': 1}, .22),
         'abrazo': ((2, 2, 1), {'sin_jugar': 1, 'polemico': -1}, .10),
         'asado': ((3, 1, 0), {'joven': 1, 'mercenario': 1, 'profesional': -2}, .18),
         'jamas': ((0, 1, 2), {'profesional': 2, 'veterano': 1, 'joven': -1, 'polemico': -2, 'jugo': -1}, .15),
         'utilero': ((2, 1, 0), {'veterano': 1, 'lider': 1, 'mercenario': -2}, .15),
         'llora': ((1, 1, 2), {'joven': 1, 'jugo': 1, 'veterano': -1, 'mercenario': -1}, .10),
         'regreso': ((1, 1, 1), {'lider': 2, 'joven': 1, 'profesional': 1, 'mercenario': -4, 'veterano': -1}, .20)}
FRASES_FINAL = {
    'peligro': {
        'cara': ("Esta la pongo yo en mi cuenta. Ustedes preocúpense del domingo.",
                 "Si alguien tiene que salir en el noticiero, salgo yo.",
                 "El planteamiento fue mío. El ridículo, por tanto, también.",
                 "Que me silben a mí. Ya tengo práctica y tapones."),
        'bronca': ("¡Nos estamos hundiendo y algunos preocupados por el peinado!",
                   "¡Así se baja: caminando y con cara de que no pasa nada!",
                   "¡Al que no le duela la tabla, que me la mire otra vez!",
                   "¡Quiero piernas, no excusas! ¡Las excusas no bajan a marcar!"),
        'gente': ("Hubo gente que viajó ocho horas en bus. Sin aire. Mírenla bien.",
                  "La señora de la tribuna vendió empanadas para venir a verlos.",
                  "Esos de la curva siguen cantando. Ni ellos saben por qué.",
                  "No jugamos para la tabla. Jugamos para el que pagó la boleta con la quincena."),
        'telefonos': ("Teléfonos a la bolsa. El mundo puede sobrevivir sin sus historias.",
                      "Desde hoy nadie lee comentarios. Ni los de su mamá.",
                      "Hasta salir del hueco, cero redes. Sí, también el que baila.",
                      "Apaguen todo. Lo único que vibra esta semana son las piernas."),
    },
    'ultima': {
        'capitan': ("Yo ya hablé todo el año. Capitán, es tuyo.",
                    "Me callo. El que lleva la cinta sabe lo que duele esto.",
                    "Que hable el capitán. Y si llora, que llore hablando.",
                    "Pararse, capitán. Dígales lo que a mí no me creen."),
        'silencio': ("(Se sienta en un balde. Mira el escudo. No dice nada.)",
                     "(Borra la pizarra despacio y la deja en blanco.)",
                     "(Reparte agua uno por uno, sin abrir la boca.)",
                     "(Cierra la puerta y se queda de pie. Todos entienden.)"),
        'calculadora': ("Al que vea sacando cuentas le escondo el celular en la sopa.",
                        "No hay combinaciones ni rezos ajenos. Se gana y se duerme.",
                        "La calculadora no patea. Ustedes sí, en teoría.",
                        "Olvídense de la otra cancha. La nuestra es la única que tiene nuestros arcos."),
        'familia': ("Antes de irse, miren la pantalla. Hay gente saludando en pijama.",
                    "Su mamá grabó esto. Sí, la tuya también. No te escondas.",
                    "Los niños dibujaron el escudo. Quedó torcido y aun así da ánimo.",
                    "Por ellos, no por mí. Aunque por mí también estaría bien."),
    },
    'salvado': {
        'abrazo': ("¡Vengan todos! ¡El que no jugó, también, que sufrió sentado!",
                   "Abrácense. Hasta con el sudado, hoy no se discrimina.",
                   "Nos quedamos juntos porque nos salvamos juntos.",
                   "¡Al centro! Y despacio, que todavía me tiemblan las rodillas."),
        'asado': ("¡Esta noche asado, y paga el que les habla!",
                  "Carne, música y prohibido mencionar la tabla.",
                  "Yo pongo la parrilla. La directiva pone la cara de susto.",
                  "Hoy se come. Mañana el preparador físico llora, no ustedes."),
        'jamas': ("Disfruten cinco minutos. Ya. Ahora, nunca más este susto.",
                  "Nos salvamos, no ganamos nada. Que quede claro antes de la foto.",
                  "El año que viene no quiero rezar en la última curva.",
                  "Celebren, pero con vergüenza. Un poquito, lo justo."),
        'utilero': ("¡Al aire el utilero! El único que no falló un pase en todo el año.",
                    "Manteen a don Pepe, que lavó las medias del sufrimiento.",
                    "¡Arriba el utilero! Con cuidado, que tiene las llaves.",
                    "El héroe no patea: dobla camisetas. ¡A volar!"),
    },
    'descendido': {
        'cara': ("El responsable soy yo. No bajen la cabeza: esa hoy me toca bajarla a mí.",
                 "Se fueron de categoría conmigo al mando. Eso lo firmo yo.",
                 "Si hay que pedir perdón en la tribuna, voy primero y solo.",
                 "No busquen culpables en el espejo. El mío es más grande."),
        'llora': ("Ven acá. Llora tranquilo, que la toalla es del club.",
                  "No te tapes la cara. Hoy duele porque te importaba.",
                  "(Lo abraza y no lo suelta hasta que respira.)",
                  "Tranquilo, muchacho. Una tabla no dice quién eres."),
        'regreso': ("Volvemos el año que viene. Anoten la fecha, no es broma.",
                    "Esta camiseta sube otra vez. Con ustedes o por encima de ustedes.",
                    "Hoy bajamos. Mañana empieza la subida, a las siete en punto.",
                    "Les prometo una vuelta olímpica. Chiquita, pero nuestra."),
        'silencio': ("(Se quita la corbata y se sienta en el piso con ellos.)",
                     "(Apaga la música que alguien puso por error.)",
                     "(Mira uno por uno. No hay reproche, solo cansancio.)",
                     "(Deja el café sobre la banca. Se enfría y nadie habla.)"),
    },
}


def _marcas(estado: dict) -> dict:
    """Lo ya dicho esta temporada en este club (sin escribir nada)."""
    d = (estado.get('datos_carrera') or {}).get('charla_descenso') or {}
    vale = d.get('temporada') == int(estado.get('temporada', 1) or 1) and d.get('club') == getattr(estado.get('mi_equipo'), 'nombre', '')
    return d if vale else {}


def marcar_descenso(estado: dict, sit: str, jornada: int) -> None:
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    d = dict(_marcas(estado)) or {'temporada': int(estado.get('temporada', 1) or 1), 'club': estado['mi_equipo'].nombre}
    d['dichas'] = sorted(set(d.get('dichas', [])) | {sit})
    if sit == 'peligro':
        d['jornada_peligro'] = jornada
    dc['charla_descenso'] = d


def situacion_descenso(estado: dict, partido, modo: str = 'liga') -> Optional[str]:
    """Tras tu partido de liga (ya en la tabla): 'peligro', 'ultima', 'salvado', 'descendido' o None. No cambia nada."""
    try:
        from alpha_football.paises import sin_descenso
        from alpha_football.prensa import _puntos_antes_de
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if (modo != 'liga' or estado.get('reto_partido') or liga is None or mi is None or not getattr(partido, 'jugado', False)
                or mi.id not in (partido.local_id, partido.visitante_id)
                or getattr(liga, 'division', 1) != 1 or sin_descenso(getattr(liga, 'tipo', ''))):
            return None
        n, total, jornada = len(liga.equipos), int(liga.num_jornadas), int(partido.jornada)
        r = total - jornada                                     # los partidos que quedan
        if n < 4 or r < 0:
            return None
        ahora = {x.id: int(x.puntos or 0) for x in liga.equipos}
        antes = _puntos_antes_de(liga, jornada)
        orden = sorted(liga.equipos, key=lambda x: (x.puntos, x.gf - x.gc, x.gf), reverse=True)
        puesto = next(i + 1 for i, x in enumerate(orden) if x.id == mi.id)

        def alcanzan(pts: dict, quedan: int) -> int:            # cuántos pueden igualarte o pasarte
            return sum(1 for k, v in pts.items() if k != mi.id and v + 3 * quedan >= pts[mi.id])

        def bajo(pts: dict, quedan: int) -> bool:
            return sum(1 for k, v in pts.items() if k != mi.id and v > pts[mi.id] + 3 * quedan) >= n - 2
        abajo = puesto >= n - 1 if r == 0 else bajo(ahora, r)
        seguro = puesto <= n - 2 if r == 0 else alcanzan(ahora, r) <= n - 3
        marcas = _marcas(estado)
        dichas = marcas.get('dichas', [])
        if abajo:
            return None if 'descendido' in dichas or bajo(antes, r + 1) else 'descendido'
        if seguro:                                              # solo si venías sufriendo y se cerró hoy
            sufria = bool(dichas) or 1 + sum(1 for k, v in antes.items() if k != mi.id and v > antes[mi.id]) >= n - 3
            ya = alcanzan(antes, r + 1) <= n - 3
            return 'salvado' if sufria and not ya and 'salvado' not in dichas else None
        if r == 1:
            return None if 'ultima' in dichas else 'ultima'
        cerca = puesto >= n - 2 or ahora[mi.id] - int(orden[n - 2].puntos or 0) <= 3
        reciente = jornada - int(marcas.get('jornada_peligro', -99)) < CADA_PELIGRO
        return 'peligro' if r >= 2 and jornada * 3 > total * 2 and cerca and not reciente else None
    except Exception as e:
        logger.error(f"charla: no se pudo saber cómo quedó el descenso: {e}")
        return None


def frase_final(estado: dict, sit: str, op: str) -> str:
    """La que toca: la siguiente a la última que se dijo."""
    usadas = (estado.get('datos_carrera') or {}).get('charla_descenso_frases') or {}
    fs = FRASES_FINAL[sit][op]
    return fs[(int(usadas.get(f'{sit}.{op}', -1)) + 1) % len(fs)]


def _puntos_final(j, op: str, resultado: str, minutos: int, hay_lider: bool) -> int:
    por_resultado, ajustes, _riesgo = _PEGA[op]
    edad = int(getattr(j, 'edad', 25) or 25)
    es = {getattr(j, 'personalidad', ''), 'jugo' if minutos >= 45 else 'sin_jugar' if minutos <= 0 else '',
          'veterano' if edad >= 31 else 'joven' if edad <= 21 else '', '' if hay_lider else 'sin_lider'}
    return por_resultado['gep'.index(resultado)] + sum(v for k, v in ajustes.items() if k in es)


def dar_final(estado: dict, sit: str, op: str, plantel: list, visibles: list, minutos: dict, resultado: str,
              rng: Optional[random.Random] = None) -> dict:
    """Mueve la moral de todo el plantel. `resultado`: 'g', 'e' o 'p'. Devuelve lo mismo que `dar` para pintarlo."""
    from alpha_football.prensa import mover_moral
    azar = rng or random
    al_reves = azar.random() < _PEGA[op][2]
    hay_lider = any(K.es_lider(j) for j in plantel)
    puntos = {}
    for j in plantel:
        r = _puntos_final(j, op, resultado, int(minutos.get(j.id, 0)), hay_lider) + azar.choice((-1, 0, 0, 1)) - (3 if al_reves else 0)
        puntos[id(j)] = max(-TOPE_FINAL, min(TOPE_FINAL, r))
        mover_moral([j], puntos[id(j)])
    media = sum(puntos.values()) / max(1, len(puntos))
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    usadas = dc.setdefault('charla_descenso_frases', {})
    usadas[f'{sit}.{op}'] = (int(usadas.get(f'{sit}.{op}', -1)) + 1) % len(FRASES_FINAL[sit][op])
    texto = ("Salió al revés: alguien murmuró y se armó." if al_reves and media < 0 else "El vestuario se puso de pie." if media >= 2 else
             "Cayó bien, dentro de lo que cabe." if media >= .5 else "Unos asintieron, otros miraron el piso." if media > -.5 else
             "Se hizo un silencio feo.")
    suben, bajan = sum(v > 0 for v in puntos.values()), sum(v < 0 for v in puntos.values())
    efecto = f"Moral del plantel: suben {suben}, bajan {bajan}."
    return {'tono': op, 'reacciones': sorted(((j, puntos.get(id(j), 0)) for j in visibles), key=lambda x: -x[1]),
            'media': media, 'texto': texto, 'efecto': efecto}
