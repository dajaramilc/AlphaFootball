# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Situaciones que pasan DURANTE el partido (v0.4.30.0)
Todas afectan algo. {club} es el equipo 'propio' de la situación, {rival} el otro y {j} un jugador de {club} en cancha.
`casa`: el propio siempre es el local (cosas de su tribuna). Lo que se le cuenta al jugador sale de `consecuencia`, armado
con los efectos reales, para que el texto nunca prometa algo que no pasó. Sin pygame.
"""
from __future__ import annotations

P_MINUTO = 0.0175          # ~1,5 por partido


def _at(lado, factor, dur): return {'tipo': 'ataque', 'lado': lado, 'factor': factor, 'duracion': dur}
def _de(lado, factor, dur): return {'tipo': 'defensa', 'lado': lado, 'factor': factor, 'duracion': dur}
def _en(lado, valor, a='equipo'): return {'tipo': 'energia', 'lado': lado, 'a': a, 'valor': valor}
def _mo(lado, valor, a='equipo'): return {'tipo': 'moral', 'lado': lado, 'a': a, 'valor': valor}
def _am(lado): return {'tipo': 'amarilla', 'lado': lado}
def _ro(lado): return {'tipo': 'roja', 'lado': lado}
def _le(lado): return {'tipo': 'lesion', 'lado': lado, 'dias': [2, 10]}
def _ds(minutos): return {'tipo': 'descuento', 'minutos': minutos}


def _i(id_, peso, desde, hasta, textos, *efectos, casa=False):
    return {'id': id_, 'peso': peso, 'minutos': (desde, hasta), 'textos': textos, 'efectos': list(efectos), 'casa': casa}


P, R, A = 'propio', 'rival', 'ambos'
INCIDENTES: list = [
    _i('perro_cancha', 6, 10, 85, ["¡Perro en la cancha! Le hace un caño a {j} y se lleva la ovación de la tarde.",
       "Un perro se roba el balón y nadie lo alcanza. Ya hay clubes preguntando por la cláusula.",
       "Entra un perro, se echa en el punto penal y no lo mueve ni el árbitro."], _at(P, 0.90, 10), _ds(2)),
    _i('lluvia_fuerte', 6, 1, 80, ["Se vino el aguacero: el balón se frena en cada charco y {j} ya perdió un guayo en el barro.",
       "Diluvio. El juez de línea pregunta si alguien trajo bote.",
       "Cae agua como para suspender la misa. Aquí se sigue jugando."], _at(A, 0.88, 15), _en(A, -6)),
    _i('apagon', 5, 20, 85, ["Se apagó un reflector. Alguien enchufó la olla de la lechona donde no era.",
       "Media cancha a oscuras: {j} juega de memoria.", "Se fue la luz. El presidente jura que sí pagó el recibo."],
       _at(A, 0.92, 10), _ds(4)),
    _i('hincha_abrazo', 5, 15, 90, ["Un hincha salta a la cancha, abraza a {j} y pide foto. Sale movida y pide otra.",
       "Invasión de un solo hincha: corre 60 metros, más que varios de los titulares.",
       "Un señor en pantuflas entra a darle indicaciones a {j}. Tenía razón."], _mo(P, 4), _ds(2), casa=True),
    _i('balon_pinchado', 5, 5, 80, ["El balón se pinchó con el remate de {j}. O pegó durísimo o era muy barato.",
       "Se desinfla el balón en pleno ataque de {club}. Buscan otro en la tienda de la esquina.",
       "Balón ponchado. {j} jura que él no fue."], _at(P, 0.92, 6), _ds(2)),
    _i('guayo_roto', 5, 10, 80, ["A {j} se le abrió el guayo como boca de cocodrilo. Sigue jugando con cinta.",
       "{j} pierde la suela en plena carrera. La suela llegó primero al área.",
       "Se le rompió el guayo a {j} y el utilero solo trajo talla 36."], _at(P, 0.90, 10), _en(P, -6, 'uno')),
    _i('dt_reclama', 5, 20, 85, ["El banco de {club} le explica el reglamento al árbitro a los gritos. No agradece la clase.",
       "Protesta masiva de {club}: hasta el conductor del bus se metió a reclamar.",
       "Vuela una botella de agua desde el banco de {club}. Estaba llena, qué desperdicio."], _am(P), _mo(P, 4)),
    _i('pelea_banco', 4, 25, 85, ["Se armó la grande en los bancos: empujones, gritos y un chicle en el pelo del preparador.",
       "Los suplentes de los dos equipos se pelean por una sombrilla.",
       "Bronca general. Dos que ni jugaban ya están despeinados."], _am(P), _am(R), _ds(3)),
    _i('pito_tribuna', 5, 5, 90, ["Alguien pita desde la tribuna y {j} se frena solo frente al arco.",
       "Un pito misterioso para la jugada de {club}. En la grada un niño sonríe.",
       "Suena un pito y {j} deja el balón quieto. No era el árbitro, era el vendedor de paletas."], _at(P, 0.90, 6)),
    _i('arbitro_calambre', 4, 25, 85, ["Se acalambró el árbitro. {j} lo estira con más cariño del reglamentario.",
       "El árbitro pide cambio, pero no tiene suplente. Se toma un suero y sigue.",
       "Calambre arbitral: los dos equipos aprovechan para hidratarse y chismosear."], _en(A, 4), _ds(4)),
    _i('ola', 5, 20, 80, ["La tribuna hace la ola y {j} se queda mirándola.",
       "Ola perfecta en el estadio. Hasta la suplencia se paró.", "Va la ola, vuelve la ola y {club} se crece."],
       _at(P, 1.10, 8), _mo(P, 3), casa=True),
    _i('humo', 5, 5, 70, ["Tanto humo de colores que {j} le hizo un pase a un fotógrafo.",
       "Humo en la cancha: no se ve nada, igual que en la defensa.",
       "La tribuna prendió bengalas y el partido parece una quinceañera."], _de(A, 0.92, 8), _ds(4)),
    _i('laser', 4, 30, 85, ["Un láser verde le baila en la cara al arquero de {rival}. Parece un gato.",
       "Apuntan con láser a la defensa de {rival}. El árbitro busca al chistoso.",
       "Lucecita verde sobre el arquero de {rival}: ataja, pero para el otro lado."], _de(R, 0.90, 8), casa=True),
    _i('valla', 4, 15, 80, ["{j} no frenó y se comió la valla de la panadería patrocinadora.",
       "{j} atraviesa la publicidad. Nunca un anuncio tuvo tanto impacto.",
       "Choque de {j} contra la valla. La valla pide cambio."], _en(P, -12, 'uno'), _ds(2)),
    _i('choque_companeros', 2, 15, 85, ["{j} choca con su propio compañero. Los dos gritaron «¡mía!».",
       "Fuego amigo en {club}: cabeza contra cabeza y a dormir un rato."], _le(P), _ds(3)),
    _i('celebra_antes', 2, 25, 85, ["En {rival} uno celebró antes de tiempo, saltó y cayó mal. El balón nunca entró.",
       "Uno de {rival} hizo una voltereta para la cámara y no le salió."], _le(R), _ds(2)),
    _i('golpe_palo', 2, 15, 85, ["{j} llegó tarde al balón y puntual al palo. Pide hielo.",
       "{j} abraza el poste sin querer. El poste está bien."], _le(P), _mo(R, 2)),
    _i('mordisco', 1, 30, 88, ["{j} le mordió la oreja a un rival. Dice que tenía hambre. Afuera.",
       "Mordisco de {j}: el árbitro saca la roja y una servilleta."], _ro(P), _mo(P, -3)),
    _i('cabezazo_mascota', 1, 30, 88, ["Uno de {rival} le pegó un cabezazo a la mascota. La mascota tiene familia. Roja.",
       "En {rival} le quitan la cabeza a la mascota de una patada. Expulsado."], _ro(R), _mo(P, 3), casa=True),
    _i('simulacion', 5, 15, 88, ["{j} se tira a la piscina sin que lo toquen. Le dan amarilla y un premio de teatro.",
       "{j} rueda ocho veces por un soplido. Tarjeta.", "Clavado perfecto de {j}: 9,5 los jueces, amarilla el árbitro."], _am(P)),
    _i('camiseta_jalon', 5, 15, 88, ["En {rival} casi le quitan la camiseta a {j}. El jugador quedó en ombliguera.",
       "Jalón descarado a {j}. La camiseta ahora es talla doble."], _am(R), _at(P, 1.06, 5)),
    _i('viento', 5, 1, 85, ["Qué ventarrón: el saque de {j} casi se le devuelve.",
       "El viento se llevó una gorra, dos sombrillas y el centro de {j}."], _at(A, 0.92, 15)),
    _i('calor', 5, 20, 80, ["Hace tanto calor que {j} pidió cambio de clima.",
       "38 grados: al césped le salió sudor.", "El termómetro del estadio se rindió."], _en(A, -8), _de(A, 0.95, 10)),
    _i('charco', 4, 5, 85, ["El balón se clavó en un charco y {j} pasó de largo como en patines.",
       "Hay un charco en el área de {club} con nombre propio y dos patos."], _de(P, 0.92, 10)),
    _i('banda_papayera', 5, 10, 88, ["Llegó la papayera a la tribuna y {club} juega al ritmo del bombo.",
       "Suena la banda y {j} mete un taconazo bailable."], _at(P, 1.10, 10), _en(P, 3), casa=True),
    _i('silbatina', 5, 25, 88, ["La tribuna de {club} chifla a los suyos. A {j} hasta la mamá.",
       "Pitos para {club} en su propia casa. Alguien quemó el abono."], _mo(P, -4), _at(P, 0.94, 8), casa=True),
    _i('ole', 4, 50, 90, ["Empiezan los «¡ole!» con cada toque de {club}. En {rival} están furiosos.",
       "«¡Ole!», canta la grada, y {rival} sale a cazar tobillos."], _mo(R, -4), _am(R), casa=True),
    _i('masajista', 4, 30, 85, ["El masajista de {club} entra con una pomada secreta. {j} sale corriendo como nuevo.",
       "Rocían a {j} con el espray milagroso. Resucitó."], _en(P, 8, 'uno'), _ds(1)),
    _i('empanada', 4, 20, 85, ["Le tiran una empanada a {j} y él se la come. Energía es energía.",
       "{j} recibe un tamal desde la tribuna. No lo rechaza."], _en(P, 6, 'uno'), _mo(P, 2, 'uno')),
    _i('empacho', 4, 15, 75, ["A {j} le está pasando factura la bandeja paisa del almuerzo.",
       "{j} corre raro. El utilero señala el baño con discreción."], _en(P, -15, 'uno'), _at(P, 0.95, 8)),
    _i('novia_tribuna', 4, 15, 85, ["Aparece un cartel: «{j}, ¿te casas conmigo?». Se puso rojo y corre el doble.",
       "Alguien le lanza flores a {j}. Hoy anda inspirado."], _mo(P, 6, 'uno'), _at(P, 1.06, 10)),
    _i('ex_tribuna', 4, 15, 85, ["{j} vio a su ex en la tribuna y con el arquero suplente. Se le olvidó el fuera de lugar.",
       "Enfocan a la ex de {j} en la pantalla gigante. El técnico pide que apaguen eso."], _mo(P, -8, 'uno'), _at(P, 0.94, 10)),
    _i('gallina', 4, 10, 85, ["Una gallina en el área de {rival}. Marca mejor que los centrales.",
       "Soltaron una gallina y la defensa de {rival} corre detrás. No la agarran."], _de(R, 0.90, 8), _ds(2)),
    _i('dron', 4, 10, 85, ["Un dron sobrevuela el entrenamiento táctico de {rival}. Digo, el partido.",
       "Cae un dron con la alineación de {rival} pegada con cinta."], _de(R, 0.93, 10), _ds(2)),
    _i('papelito', 5, 20, 88, ["Le llega a {j} un papelito del banco. Dice «corran» y funcionó.",
       "{j} lee el papelito del técnico: es la lista del mercado, pero motiva."], _de(P, 1.10, 10)),
    _i('cadenita', 4, 5, 60, ["El árbitro descubre que {j} juega con cadena, reloj y dos anillos.",
       "{j} se devuelve a quitarse los aretes. Son siete."], _am(P), _ds(1)),
    _i('sprint_epico', 4, 60, 90, ["{j} arenga a los suyos con un discurso de película. Lloró hasta el juez de línea.",
       "«¡Vamos, carajo!», grita {j}, y {club} mete segunda."], _at(P, 1.12, 10), _en(P, -4)),
    _i('himno', 4, 1, 12, ["{club} todavía canta el himno y ya están jugando.",
       "{j} sigue firmando autógrafos. El partido arrancó hace rato."], _de(P, 0.90, 6)),
    _i('abejas', 3, 15, 80, ["¡Abejas! Todos al piso. Es la mejor línea defensiva del torneo.",
       "Un enjambre invade el estadio y los 22 se tiran al suelo."], _en(A, 5), _ds(5)),
    _i('mascota_baila', 4, 15, 85, ["La mascota de {club} baila detrás del arco y desconcentra a {rival}.",
       "La mascota de {club} imita al arquero de {rival}. Le sale mejor."], _de(R, 0.94, 8), _mo(P, 2), casa=True),
]


def consecuencia(inc: dict, club: str, rival: str, j: str = '') -> str:
    """Qué cambió de verdad, armado con los efectos: «Millos: ataque -10 % por 10 min · +2 min de descuento»."""
    quien = {P: club, R: rival, A: 'Los dos equipos'}
    out = []
    for ef in inc['efectos']:
        t, lado = ef['tipo'], quien.get(ef.get('lado'), '')
        if t in ('ataque', 'defensa'):
            out.append(f"{lado}: {t} {round((ef['factor'] - 1) * 100):+d} % por {ef['duracion']} min")
        elif t in ('energia', 'moral'):
            sujeto = j if ef['a'] == 'uno' and ef['lado'] == P and j else lado
            out.append(f"{sujeto}: {'energía' if t == 'energia' else 'moral'} {ef['valor']:+d}")
        elif t == 'descuento':
            out.append(f"+{ef['minutos']} min de descuento")
        else:
            out.append(f"{lado}: {({'amarilla': 'tarjeta amarilla', 'roja': 'tarjeta roja', 'lesion': 'un lesionado'})[t]}")
    return " · ".join(out)


def sortear(minuto, rng, usados: set):
    """La situación de ese minuto o None. No repite las de `usados` (y anota ahí la que salga). Solo usa `rng`."""
    if rng.random() >= P_MINUTO:
        return None
    m = int(minuto)
    cands = [i for i in INCIDENTES if i['minutos'][0] <= m <= i['minutos'][1] and i['id'] not in usados]
    if not cands:
        return None
    inc = rng.choices(cands, weights=[i['peso'] for i in cands])[0]
    usados.add(inc['id'])
    return {**inc, 'texto': rng.choice(inc['textos'])}
