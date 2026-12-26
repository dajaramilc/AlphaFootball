# -*- coding: utf-8 -*-
"""Lo que se dice en la mesa de negociación, según quién habla y cómo va la cosa. Los datos van entre llaves:
{oferta} y {pide} ya vienen escritos como dinero, {club} es el dueño del pase, {j} el apellido y {mio} tu club."""
from __future__ import annotations

import random

CHARLA = {
    # ---- el club abre la puerta
    'saludo_club': (
        "Te escucho. Tengo asado a las dos.", "Pasa, siéntate. El café lo pagas tú.", "Si vienes a regalar plata, bienvenido.",
        "Otro que viene por {j}. Saca número.", "Habla claro y con ceros.", "Mi secretaria dice que traes cara de rebaja.",
        "{mio}, qué honor. ¿Trajiste billetera?", "Tengo cinco minutos y cero ganas de vender."),
    'saludo_figura': (
        "¿{j}? Es la foto de la entrada. Piénsalo bien.", "Preguntas por la joya. Las joyas se pagan.",
        "Si vendo a {j}, me queman el carro. Convénceme.", "La camiseta de {j} paga la luz del estadio.",
        "Mi hijo tiene un afiche de {j}. Ofrece por los dos.", "Con {j} no hay descuento ni en Navidad."),
    'saludo_suplente': (
        "¿{j}? Claro que lo conozco. Creo.", "{j} calienta tan bien la banca que da pena moverlo.", "Por {j} escucho. Hasta te sirvo agua.",
        "Justo hablábamos de {j}. Bueno, no, pero podemos.", "Llévate a {j} y te regalo el paraguas."),
    'saludo_clasico': (
        "Mira quién vino. Límpiate los pies.", "¿Venderle a {mio}? Mi abuela me deshereda.", "Con ustedes solo hablo por si se pierden.",
        "Grabo esta reunión para que mi hinchada se ría.", "Al clásico se le gana, no se le vende."),
    'saludo_apuros': (
        "Pasa, pasa. ¿Efectivo o transferencia?", "Llegas en buen momento. Bueno, en mal momento. Para nosotros.",
        "Todo está en venta menos la cafetera.", "Seré directo: hay que pagar sueldos el viernes."),
    'saludo_descontento': (
        "{j} ya vació el casillero. Hablemos.", "Dice que se quiere ir. Lo dice a gritos.", "Entre tú y yo, {j} ya ni saluda al utilero.",
        "Lleva una semana entrenando con la maleta."),
    'saludo_prestamo': (
        "¿Prestado? Lo cuidas como si fuera tuyo.", "Te lo presto, pero vuelve entero.", "La última vez me devolvieron a uno con ocho kilos más.",
        "Un préstamo. O sea, lo quieres gratis."),
    # ---- el jugador
    'saludo_libre': (
        "Estoy libre, pero no regalado.", "Sin club y sin apuro. Bueno, con algo de apuro.", "Tengo tiempo, tacos limpios y una factura de gas.",
        "Me llamaron tres clubes. Dos eran número equivocado.", "Entreno en el parque. Los perros ya me marcan bien."),
    'saludo_renovar': (
        "Hablemos de mi sueldo. Sin lloriqueos.", "Vine con mi representante, mi primo y una calculadora.", "Quiero quedarme. También quiero una piscina.",
        "Mi mamá dice que valgo más.", "Me gusta esto. Me gustaría más con otro cero."),
    'saludo_renovar_mal': (
        "Vine porque me obligó mi representante.", "Te aviso que hoy no estoy para chistes.", "Me tienes olvidado y ahora sí me conoces.",
        "Dame un motivo para quedarme. Que se pueda depositar."),
    'saludo_renovar_bien': (
        "Aquí me quiero retirar. Pero comiendo bien.", "Soy feliz. No se lo digas a mi representante.", "Por mí firmo en una servilleta. Con buen número.",
        "Ya me hice el tatuaje del club, así que no abuses."),
    'saludo_joven': (
        "¿Yo? ¿En {mio}? Espera, llamo a mi mamá.", "Quiero jugar, crecer y un carro que no arranque empujado.", "Mi papá lee los contratos. Es carnicero.",
        "Estoy listo. Nervioso, pero listo."),
    'saludo_veterano': (
        "A mi edad, el sueldo va por delante y las rodillas atrás.", "He firmado más contratos que autógrafos.", "Vengo a enseñar. Correr se cobra aparte.",
        "Un último baile. Con buena orquesta."),
    'saludo_estrella': (
        "Me gusta tu proyecto. Ahora háblame de mi proyecto.", "Pido poco: el diez, el sol y buen sueldo.", "¿Dónde pondrían mi estatua?",
        "Traigo goles, portadas y un peluquero propio."),
    'saludo_jugador': (
        "El club ya dijo que sí. Falto yo, que soy el caro.", "Bueno, cuéntame. ¿Cómo es la comida allá?", "Me gusta {mio}. Falta que me guste el número.",
        "Mi representante está al teléfono. Respira por mí.", "Ya miré casas. Son caras, por si no sabías."),
    # ---- tú ofreces
    'tu_oferta': (
        "Te doy {oferta}.", "Pongo {oferta} sobre la mesa.", "Vengo por {j}: {oferta}.", "{oferta} y nos vamos a comer.",
        "Mi oferta es {oferta}. Buena, bonita y firmada.", "Por {j}, {oferta}. Sin letra chica."),
    'tu_sube': (
        "Está bien, subo a {oferta}.", "Me estiro: {oferta}.", "{oferta}, y ya me duele el bolsillo.", "Última. Bueno, penúltima: {oferta}.",
        "Encontré algo en el sofá: {oferta}.", "Va {oferta}. Mi tesorero está llorando."),
    'tu_baja': (
        "Lo pensé mejor: {oferta}.", "Bajo a {oferta}. Vi el último partido.", "Ahora son {oferta}. El café estaba frío.", "{oferta}. Cada minuto aquí descuenta."),
    'tu_igual': ("Lo repito por si no oíste: {oferta}.", "{oferta}. Con cariño, pero {oferta}.", "Mismo número, mejor sonrisa: {oferta}."),
    'tu_clausula': (
        "Pago la cláusula: {oferta}. Que empaque.", "{oferta}, la cláusula completa. Buenas tardes.", "No vine a regatear: {oferta} y me lo llevo.",
        "Cláusula pagada: {oferta}. ¿Dónde firmo?"),
    'tu_prestamo': ("Préstamo de {meses} meses y pago el {pct}% del sueldo.", "Me lo prestas {meses} meses y pongo el {pct}% del sueldo.",
                    "{meses} meses, {pct}% del sueldo y te lo devuelvo peinado."),
    'tu_contrato': (
        "{oferta} al año, {anios}, cláusula ×{clau}.", "Te ofrezco {oferta} al año por {anios}. Cláusula ×{clau}.", "Firma aquí: {anios}, {oferta} cada uno, cláusula ×{clau}."),
    'tu_contrato_otra': (
        "Lo mejoro: {oferta} al año, {anios}, cláusula ×{clau}.", "A ver ahora: {oferta} al año, {anios}, cláusula ×{clau}.", "Rehice cuentas: {oferta} por {anios}, cláusula ×{clau}."),
    'tu_contrato_baja': ("Pensándolo bien: {oferta} al año, {anios}, cláusula ×{clau}.", "Ajusté el número: {oferta} al año, {anios}, cláusula ×{clau}."),
    'tu_prestamo_jugador': ("Vente a préstamo {meses} meses.", "Son {meses} meses. Vienes, juegas y vuelves famoso.", "{meses} meses aquí y me cuentas."),
    # ---- el club contesta
    'club_acepta': (
        "{oferta}. Trato hecho, no lo pienses más.", "Por {oferta} hasta lo llevo yo al aeropuerto.", "Acepto {oferta}. Voy a extrañarlo hasta el almuerzo.",
        "{oferta} está bien. Cuida a {j}, come mucho.", "Hecho por {oferta}. Mi tesorero acaba de sonreír.", "Acepto {oferta}. Ahora convéncelo a él."),
    'club_clausula': (
        "Pagas la cláusula. No puedo negarme, y créeme que busqué.", "La cláusula completa. Mi abogado dice que me calle.", "Cláusula pagada. Llévatelo antes de que llore.",
        "Contra la cláusula no puedo. Contra ti, en la cancha, sí."),
    'club_ridicula': (
        "¿{oferta}? Con eso te vendo el balón. Quiero {pide}.", "{oferta} es lo que gasto en césped. Son {pide}.",
        "Me reí, gracias. Ahora en serio: {pide}.", "¿Eso es la oferta o la propina? Son {pide}.", "Voy a colgar tu oferta en el baño. Son {pide}.",
        "Por {oferta} te mando una foto firmada. {j} vale {pide}."),
    'club_lejos': (
        "Vas lejos. {j} sale por {pide}.", "Falta un buen pedazo: quiero {pide}.", "Con {oferta} no abro ni la puerta. {pide}.",
        "Sigue subiendo, que hay ascensor: {pide}.", "Mi número es {pide}. El tuyo es un chiste corto.", "Por menos de {pide}, {j} se queda a comer."),
    'club_cerca': (
        "Te acercas, pero son {pide}.", "Un empujón más: {pide}.", "Casi. Quiero {pide} y nos damos la mano.", "Ya nos entendemos. Falta llegar a {pide}."),
    'club_igual': (
        "Eso ya lo dijiste. Yo también: {pide}.", "¿Hay eco? Son {pide}.", "Repetir no suma. {pide}.", "Te oí la primera vez. {pide}."),
    'club_baja': (
        "¿Bajaste? Así no se regatea. {pide}.", "Vas para atrás, como mi lateral. {pide}.", "Cada vez ofreces menos. Yo no: {pide}.", "Interesante táctica. Mala, pero interesante: {pide}."),
    'club_cansado': (
        "Llevamos {n} ofertas. Pide pizza o pon {pide}.", "Van {n}. Ya me sé tu calculadora: {pide}.", "Mi café se enfrió dos veces. {pide} y a dormir.",
        "Oferta número {n}. Le estoy tomando cariño. {pide}."),
    'club_analiza': (
        "No es un sí ni un no. Lo analizamos.", "Déjame hablarlo con la junta. Lo analizamos.", "Hmm. Eso ya merece una reunión.", "Lo consulto con mi almohada y con el tesorero.",
        "Interesante. No te muevas."),
    'club_corta': ("Quedamos pocos: si lo vendo, juega el chofer. Solo por la cláusula, {pide}.", "No me sobra nadie. Solo la cláusula: {pide}.",
                   "Con esta plantilla no lleno ni la foto. Cláusula o nada: {pide}."),
    'club_clasico': ("¿A mi clásico? Solo por la cláusula: {pide}.", "Para ustedes hay un solo precio, la cláusula: {pide}.", "Primero vendo el estadio. O pagas la cláusula: {pide}.",
                     "Si te lo vendo, no vuelvo a mi barrio. Cláusula: {pide}."),
    'club_reciente': ("Acaba de llegar, ni ha desempacado. Solo por la cláusula, {pide}, o prestado.", "Todavía huele a nuevo. Cláusula de {pide} o préstamo."),
    'club_presta': ("Va. Pagas el {pct}% del sueldo y me lo devuelves entero.", "Trato: {pct}% del sueldo. Que juegue, no que decore.", "Con el {pct}% me sirve. Abrígalo de noche."),
    'club_no_presta': ("Con el {pct}% me sale más barato tenerlo en casa. Mínimo {pide}%.", "Quiero que pagues al menos el {pide}% del sueldo.", "¿Y el resto lo pongo yo? Mínimo {pide}%."),
    # ---- el jugador contesta
    'jug_ridicula': (
        "¿{oferta}? Eso gana mi peluquero. Quiero {pide}.", "Con {oferta} sigo viviendo con mi mamá. {pide}.", "¿Al año o al mes? Porque pido {pide}.",
        "Mi representante se atragantó. Son {pide}.", "Bonito número para empezar la burla. {pide}."),
    'jug_lejos': (
        "No me alcanza. Pido {pide} al año.", "Mi representante dice que {pide}. Yo asiento.", "Sube hasta {pide} y aprendo el himno.",
        "Le faltan ceros o ganas. {pide}.", "Por {pide} corro hasta en el calentamiento."),
    'jug_igual': ("Eso ya me lo dijiste. Sigo en {pide}.", "Mismo papel, misma respuesta: {pide}.", "Cambia el número, no el tono. {pide}."),
    'jug_baja': ("¿Me bajaste el sueldo antes de firmar? {pide}.", "Vamos al revés. Pido {pide}."),
    'jug_cansado': ("Van {n} propuestas. Mi primo ya se durmió. {pide}.", "Llevamos {n}. Si llego a la siguiente, cobro la cena. {pide}.", "Propuesta {n}. Sigo pidiendo {pide}."),
    'jug_anios': ("Con {edad} años firmo hasta {tope}. Las rodillas mandan.", "¿Tanto tiempo? Con {edad} años, máximo {tope}.", "Hasta {tope} años. Después me dedico al asado."),
    'jug_renueva': ("¡Firmo! {anios} más aguantándote.", "Hecho. {anios} más y no me cambien la taquilla.", "Aquí me quedo. {anios}, ya avisé en casa.", "Listo. {anios}. Hoy invito yo. Bueno, tú."),
    'jug_firma': ("¡Trato! ¿Qué número me toca?", "Firmo. Que alguien le avise a mi perro.", "Listo. Mañana entreno, hoy celebro.", "Hecho. {mio}, prepárate.", "¿Dónde firmo? Traje mi propio bolígrafo."),
    'jug_analiza': ("Déjame pensarlo.", "Lo hablo con mi familia y con mi primo.", "Tengo que consultarlo con la almohada.", "No me presiones, que me pongo nervioso y pido más."),
    'jugp_no': ("No voy a cruzar la ciudad para sentarme en otra banca.", "¿Prestado y sin jugar? Paso.", "Si no juego, para eso me quedo en casa."),
    # ---- tu tesorero
    'sin_caja': (
        "Tu tesorero te patea bajo la mesa: no hay tanta plata.", "No alcanza. El tesorero se tapa la cara con la carpeta.", "Esa plata no existe. La buscamos hasta en la nevera.",
        "Tu caja dice que no. Y no lo dice bonito."),
    # ---- el que te compra cuando estás en rojo
    'tu_caja_roja': (
        "Sabemos cómo está tu caja.", "Leemos los periódicos: necesitas vender.", "Con esos números rojos no estás para exigir.",
        "Tu presidente ya nos llamó. Dos veces.", "¿Ese precio con esa deuda? Qué ternura.", "El banco te aprieta a ti, no a nosotros."),
}


def frase(estado: dict, clave: str, **datos) -> str:
    """Una frase de ese momento, sin repetir hasta haberlas dicho todas. '' si no hay para esa clave."""
    todas = CHARLA.get(clave) or ()
    if not todas:
        return ''
    dichas = estado.setdefault('_charla_dichas', {}).setdefault(clave, [])
    libres = [i for i in range(len(todas)) if i not in dichas]
    if not libres:
        ultima = dichas[-1]
        dichas.clear()
        libres = [i for i in range(len(todas)) if i != ultima] or [0]
    i = random.choice(libres)
    dichas.append(i)
    return todas[i].format(**datos)
