# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Los titulares de los diarios. Un banco de formas por tipo de noticia y un solo sitio que elige:
la que cabe entera (noticias.MAX_TITULAR) y hace más que no sale.

- BANCO: {clave: (formas, formas cortas)}. Las cortas solo entran si casi ninguna de las otras cabe (nombres largos).
- elegir(estado, clave, ...): el titular ya escrito.
- escoger(estado, clave, formas, ...): lo mismo con formas de otro banco (las de cada diario, en prensa_efectos).
- cita(texto, espacio): una frase entera de lo que se dijo que quepa entre comillas, o ''.

Lo que ya salió se guarda en datos_carrera['titulares'] = {clave: [huella de la forma, de la más vieja a la última]}.
"""
from __future__ import annotations

import logging
import random
import re
import zlib
from collections import defaultdict
from typing import Any, Optional

logger = logging.getLogger(__name__)

POCAS = 3               # con menos formas que esto se suman las cortas
DESCANSO = .7           # parte de las formas que tienen que salir antes de repetir una

# {g} gana o es el protagonista, {p} pierde, {m} marcador, {n} jugador o técnico, {e} su club, {l} liga
BANCO = {
    'goleada': (
        ("{g} golea {m} a {p}", "{g} pasa por encima de {p}: {m}", "Paliza de {g} a {p}: {m}", "Baile de {g} a {p}: {m}",
         "{g} no tuvo piedad de {p}: {m}", "Festival de {g}: {m} a {p}", "{p} se come un {m} ante {g}", "{g} aplasta a {p}: {m}",
         "Día de fiesta para {g}: {m} a {p}", "{p} naufraga: {g} gana {m}", "{g} le da una lección a {p}: {m}", "Vendaval de {g}: {m} a {p}"),
        ("{g} golea {m}", "Paliza de {g}: {m}", "{g} arrasa: {m}", "Banquete de {g}: {m}", "Goleada por {m}")),
    'clasico': (
        ("Clásico para {g}: {m} ante {p}", "El clásico es de {g}: {m} a {p}", "{g} le gana el clásico a {p}: {m}",
         "{g} se queda con el clásico: {m} a {p}", "Clásico amargo para {p}: {g} gana {m}", "{g} celebra el clásico ante {p}: {m}",
         "{p} sufre el clásico: {g} gana {m}"),
        ("{g} gana el clásico {m}", "El clásico es de {g}: {m}", "{g} manda en el clásico: {m}", "Clásico con dueño: {g}, {m}",
         "{g} celebra el clásico: {m}", "Clásico: {m}")),
    'clasico_empate': (
        ("Clásico igualado: {a} {m} {b}", "Clásico sin dueño: {a} {m} {b}", "Clásico repartido: {a} {m} {b}",
         "{a} y {b} empatan el clásico: {m}", "Nadie cede en el clásico: {a} {m} {b}"),
        ("Clásico igualado {m}", "El clásico termina {m} y nadie celebra", "Nadie se queda con el clásico: {m}", "Clásico sin dueño: {m}")),
    'sorpresa': (
        ("Sorpresa: {g} vence a {p} ({m})", "Sorpresa: {p} hace el ridículo y {g} gana {m}", "Sorpresa: {g} estaba poseído ({m})",
         "Batacazo: {g} tumba a {p} ({m})", "Nadie lo vio venir: {g} le gana a {p} ({m})", "{g} da el golpe ante {p} ({m})",
         "{p} se estrella: {g} gana {m}", "David tenía razón: {g} {m} a {p}", "{g} le arruina la fiesta a {p} ({m})"),
        ("Sorpresa: {g} gana {m}", "Golpe de {g}: {m}", "Quinielas a la basura: {g} gana {m}", "Sorpresa por {m}")),
    'caida': (
        ("{p} cae de local ante {g} ({m})", "{p} tropieza en casa con {g} ({m})", "{p} sufre en casa el asalto de {g} ({m})",
         "{p} pierde en su casa con {g} ({m})", "{p} termina llorando en casa ante {g} ({m})", "Ni en casa: {p} cae con {g} ({m})"),
        ("{p} cae de local ({m})", "{p} pierde en su casa ({m})", "{p} se atraganta en casa ({m})", "{p} no puede ni en casa ({m})")),
    'campeon_liga': (
        ("{g} se proclama campeón de {l}", "{g} es el campeón de {l}", "{g} se queda con {l}", "{l} ya tiene dueño: {g}",
         "{g} levanta el trofeo de {l}", "¡{g}, campeón de {l}!", "{g} toca el cielo en {l}", "La copa de {l} viaja con {g}"),
        ("{g} es campeón", "¡{g} campeón!", "{g} da la vuelta olímpica", "{g} levanta el trofeo")),
    'asegura_liga': (
        ("{g} asegura el título de {l}", "{g} ya es campeón de {l}", "{g} cierra {l} antes de tiempo", "Nadie alcanza a {g} en {l}",
         "{g} canta campeón en {l}", "{l} se acabó: el título es de {g}"),
        ("{g} asegura el título", "{g}, campeón matemático", "{g} ya no puede ser alcanzado", "{g} canta campeón antes de tiempo")),
    'campeon_copa': (
        ("{g} es el campeón de la {c}", "{g} gana la {c}", "{g} conquista la {c}", "La {c} es de {g}", "{g} levanta la {c}",
         "¡{g}, campeón de la {c}!", "La {c} se va con {g}", "{g} reina en la {c}"),
        ("{g} gana la {c}", "La {c} es de {g}", "La {c} ya tiene campeón")),
    'descienden': (
        ("Descienden {t}", "Se van a Segunda: {t}", "Adiós a Primera: {t}", "Lágrimas por el descenso: {t}", "{t} pierden la categoría",
         "Día negro: bajan {t}"),
        ("Descienden {t}", "Bajan {t}")),
    'desciende': (
        ("Desciende {g}", "{g} pierde la categoría", "{g} se va a Segunda", "Lágrimas en {g}: descenso", "Adiós a Primera: {g}"),
        ("Desciende {g}", "Descenso de {g}")),
    'lesion': (
        ("Lesión grave de {n}", "Malas noticias en {e}: se lesiona {n}", "{e} pierde a {n} por lesión", "Parte médico: {n}, baja larga",
         "Se lesiona {n} y {e} tiembla", "{n} se rompe y {e} se preocupa", "Enfermería: {n} tiene para rato", "Golpe para {e}: {n} se lesiona",
         "{n} cambia los guayos por las muletas", "Silencio en {e}: {n} cae lesionado"),
        ("Lesión grave de {n}", "{n}, baja larga", "Se rompe {n}")),
    'record_bate': (
        ("{n} bate el récord de {s}: {v}", "Récord de {n}: {v} {s}", "{n} hace historia: récord de {s}, {v}", "Nuevo récord de {s}: {n}, {v}",
         "{n} pulveriza el récord de {s}: {v}", "{v} {s}: {n} se queda con el récord", "Nadie hizo tanto: récord de {n}, {v} {s}"),
        ("Récord de {n}: {v} {s}", "Nuevo récord de {s}: {v}", "Récord de {s}: {n}")),
    'record_mejora': (
        ("{n} no para: {v} {s} y sube su récord", "{n} estira su récord de {s}: {v}", "Van {v} {s}: {n} agranda su récord",
         "{n} mejora su propio récord: {v} {s}", "El récord de {n} ya va en {v} {s}", "{n} se supera otra vez: récord de {v} {s}",
         "¿Hasta dónde? El récord de {n} llega a {v}"),
        ("{n} sube su récord a {v}", "Récord de {n}: {v} {s}")),
    'record_cerca': (
        ("{n} acecha el récord de {s}", "{n} huele el récord de {s}", "El récord de {s} tiembla: viene {n}", "{n}, a un paso del récord de {s}",
         "{n} persigue el récord de {s}", "Cuenta atrás: {n} va por el récord de {s}"),
        ("{n} acecha el récord", "{n}, cerca del récord", "El récord de {s} tiembla")),
    'no_ven': (
        ("No ven a {n} en el equipo de {e}", "¿Dónde está {n}? {e} no lo pone", "{n} acumula polvo en {e}", "{n}, sano y sentado en {e}",
         "{e} se olvida de {n}", "{n} ya se sabe de memoria la banca", "El misterio de {n} en {e}", "{n} pide pista en {e}"),
        ("No ven a {n} en el equipo", "¿Dónde está {n}?", "{n}, borrado del equipo")),
    'racha': (
        ("{g} no para: {v} victorias seguidas", "¿Quién frena a {g}? Ya son {v} al hilo", "{g} va en piloto automático: {v} seguidas",
         "{v} de {v}: nadie puede con {g}", "{g} le tomó el gusto a ganar: van {v}", "Se busca rival para {g}: {v} al hilo",
         "{g} encadena {v} victorias", "{g} está en llamas: {v} seguidas"),
        ("{g}: {v} victorias seguidas", "¿Quién frena a {g}?", "{g} no para")),
    'crisis': (
        ("Crisis en {g}: {v} derrotas seguidas", "{g} toca fondo y sigue cavando", "{g} no levanta cabeza: {v} derrotas",
         "Van {v} derrotas y {g} no despierta", "{g} ya perdió {v} seguidas y la paciencia", "En {g} se apagó la luz: {v} caídas",
         "{g} colecciona derrotas: ya son {v}", "Sirenas en {g}: {v} derrotas al hilo"),
        ("Crisis en {g}: {v} derrotas", "{g} toca fondo", "{g} no levanta cabeza")),
    'muralla': (
        ("Nadie le hace un gol a {g}: {v} partidos en cero", "{g} cierra con candado: {v} partidos en cero", "El arco de {g} no existe para nadie: van {v}",
         "{g} bajó la persiana: {v} partidos en cero", "{v} partidos sin que le marquen a {g}", "{g} es un muro: {v} partidos en cero"),
        ("{g}: {v} partidos sin recibir goles", "{g} es un muro: van {v}", "{g} no recibe goles")),
    'lider': (
        ("{g} es el nuevo líder de {l}", "{g} se sube a la punta de {l}", "{l} cambia de dueño: manda {g}", "{g} mira a todos desde arriba en {l}",
         "{g} asalta el liderato de {l}", "Hay nuevo líder en {l}: {g}", "{g} toma el mando de {l}"),
        ("{g} es el nuevo líder", "{g}, nuevo líder", "{g} se sube a la punta", "Ahora manda {g}")),
    'fecha': (
        ("El partido de la fecha: {a} contra {b}", "Partidazo: {a} contra {b}", "{a} contra {b}: que nadie parpadee", "Choque de punteros: {a} y {b}",
         "La fecha se juega en {a} contra {b}", "{a} y {b}, frente a frente", "Todos miran a {a} contra {b}"),
        ("Partidazo: {a} contra {b}", "{a} contra {b}", "Duelo grande: {a} y {b}")),
    'revelacion': (
        ("{g}, la revelación de {l}", "{g} no pide permiso en {l}", "Nadie esperaba a {g} en la pelea", "{g} se cuela entre los grandes de {l}",
         "¿De dónde salió {g}? La sorpresa de {l}", "{g} sueña en grande"),
        ("{g} es la revelación", "La sorpresa se llama {g}")),
    'goleador': (
        ("{n} manda entre los goleadores", "{n} toma la punta del gol con {v}", "Nadie mete más que {n}: {v} goles", "{n} se queda solo en la tabla de goleo",
         "El goleador tiene nombre: {n}", "{n} ya lleva {v} y mira a todos desde arriba", "{n} afina la puntería: {v} goles"),
        ("{n}, el goleador", "{n} lidera el goleo", "Nuevo goleador de la liga")),
    'regreso': (
        ("{n} está de vuelta", "{n} recibe el alta", "{e} recupera a {n}", "Se acabó la espera: vuelve {n}", "{n} deja la enfermería",
         "Buenas noticias en {e}: vuelve {n}", "{n} se vuelve a poner los guayos"),
        ("Vuelve {n}", "Vuelve una figura")),
    'sancion': (
        ("{n}, suspendido {x}", "{n} se queda sin jugar {x}", "Castigo para {n}: {x} afuera", "{e} pierde a {n} por sanción", "{n} verá {x} desde la tribuna",
         "La tarjeta le sale cara a {n}: {x}"),
        ("{n}, suspendido", "Sanción para {n}", "Figura suspendida")),
    'veterano': (
        ("A los {v}, {n} sigue dando cátedra", "{n}, {v} años y ni una arruga en el juego", "{n} no se jubila: {v} años y como nuevo",
         "La cédula miente: {n} tiene {v}", "Como el vino: {n} a los {v}"),
        ("{n}, {v} años de clase", "{n}, un joven de {v}")),
    'promesa': (
        ("{n}, la joven promesa de {e}", "Apunten este nombre: {n}, de {e}", "{e} tiene una joya: {n}", "{n} pide un lugar entre los grandes",
         "El futuro se llama {n}", "Todos preguntan por {n}, el pibe de {e}"),
        ("{n}, joven promesa", "Apunten este nombre: {n}")),
    'carrera': (
        ("Carrera al {c}: {n} lidera", "{c}: {n} lidera la carrera", "{n} toma ventaja por el {c}", "{c}: {n} ya le hace sitio en la sala",
         "{n} suena para el {c}", "Si se votara hoy, el {c} sería de {n}", "{c}: todos persiguen a {n}"),
        ("{c}: lidera {n}", "{n}, favorito al {c}", "{c}: así va la carrera")),
    'rebajas': (
        ("Rebajas del mercado", "Abre el mercado y hay ofertas", "Clubes en apuros rematan jugadores", "Se vende barato: hay nombres en oferta",
         "Temporada de gangas en el mercado", "Jugadores con descuento"), ()),
    'rebaja': (
        ("{n} debe salir para cuadrar las cuentas de {e}", "{e} pone en oferta a {n}", "Urgencia en {e}: {v} % menos por {n}", "{e} busca caja y rebaja a {n}",
         "Oportunidad: {e} descuenta a {n}", "{n}, en liquidación en {e}", "{n} sale rebajado de {e}", "{e} le baja el precio a {n}: {v} % menos",
         "Con un {v} % de descuento: {n}, de {e}"),
        ("{n}, {v} % más barato", "Rebaja en {e}", "{n}, en oferta")),
    'rumor': (
        ("Rumor: {a} quiere a {n}", "Rumor: {n} suena en {a}", "Rumor: {a} pregunta por {n}", "Rumor: {a} prepara la chequera por {n}",
         "Rumor: {n}, en la lista de {a}", "Rumor: {a} le guiña el ojo a {n}", "Rumor: {n} aprende el himno de {a}", "Rumor: en {a} sueñan con {n}"),
        ("Rumor: quieren a {n}", "Rumor: {n} puede cambiar de club", "Rumor: {n} hace maletas")),
    'fichaje': (
        ("{n} ficha por {a}", "{a} ficha a {n}", "{n} ya es de {a}", "{a} presenta a {n}", "{n} firma con {a}", "{a} se lleva a {n}", "{n} se muda a {a}",
         "{n} jugará en {a}", "{a} cierra a {n}", "{n} deja {d} y ficha por {a}", "De {d} a {a}: se mueve {n}", "{d} pierde a {n}, nuevo en {a}"),
        ("{n} cambia de club", "{n} estrena camiseta", "Nueva casa para {n}")),
    'traicion': (
        ("Traición: {n} deja a {d} por su rival {a}", "Traición: {n} se pasa a {a}, el rival", "Traición: {n} ficha por {a}", "Traición de {n}: firma con el rival {a}",
         "Traición: {n} cruza la calle hacia {a}", "Traición: en {d} queman la camiseta de {n}"),
        ("Traición de {n}", "Traición: {n} se va al rival")),
    'ganga': (
        ("Ganga de mercado: {a} ficha a {n} por {m}", "Ganga: {n} ficha por {a} ({m})", "Ganga de mercado: {n} a {a}", "Ganga: {a} se lleva a {n} por {m}",
         "Ganga del día: {n} a {a} por {m}", "Ganga: {a} casi no paga por {n}", "Ganga: {n} a {a} a precio de saldo"),
        ("Ganga de {n}", "Ganga: {n} por {m}")),
    'generoso': (
        ("Pago generoso: {a} paga {m} por {n}", "Pago generoso: {n} por {m} a {a}", "Pago generoso de {a}: {m} por {n}", "Pago generoso: {a} rompe la alcancía por {n}",
         "Pago generoso: {n} le cuesta {m} a {a}"),
        ("Pago generoso: {a} paga {m}", "Pago generoso por {n}")),
    'record_traspaso': (
        ("Récord de traspaso: {n} ficha por {a} ({m})", "Récord de traspaso: {a} paga {m} por {n}", "Récord de traspaso: {n}, {m}", "Récord de traspaso: {a} paga {m}", "Récord de traspaso por {n}: {m}"),
        ("Récord de traspaso: {m}",)),
    'dt_llega': (
        ("{n} firma por {a}", "{a} ficha a {n}", "{n}, nuevo técnico de {a}", "{a} le entrega el equipo a {n}", "{n} toma el mando de {a}", "{a} apuesta por {n}",
         "{n} se sienta en el banquillo de {a}", "Presentado: {n} dirige a {a}"),
        ("{a} tiene técnico nuevo", "{a} ya tiene nuevo técnico", "{n} vuelve a dirigir")),
    'dt_cambio': (
        ("{n} reemplaza a {d} en {a}", "{a}: {n} por {d}", "{a} cambia a {d} por {n}", "Sale {d}, entra {n} en {a}", "{a} le da el equipo a {n}",
         "{n} toma el lugar de {d} en {a}", "{n} es el nuevo técnico de {a}", "{a} pasa página: llega {n}", "Golpe de timón en {a}: llega {n}",
         "{n} hereda el banquillo de {a}", "Relevo en {a}: {n} por {d}"),
        ("{a} cambia de técnico", "{a} estrena técnico", "Nuevo técnico en {a}", "Relevo en el banquillo de {a}")),
    'dt_despido': (
        ("{a} despide a {n}", "{n} ya no es el técnico de {a}", "Se acabó la paciencia: {a} echa a {n}", "{a} rompe con {n}", "{n}, a la calle en {a}",
         "{a} le muestra la puerta a {n}", "Fin del ciclo de {n} en {a}"),
        ("{a} despide a su técnico", "{a} busca técnico")),
    'cuenta_cobrada': (
        ("{g} le cobró la cuenta a {p}: {m}", "Deuda saldada: {g} {m} a {p}", "{g} se da el gusto ante {p}: {m}", "{g} calla a {p}: {m}", "{g} se desquita con {p}: {m}", "Venganza servida: {g} {m} a {p}"),
        ("{g} se cobra la cuenta: {m}", "{g} devuelve el golpe: {m}", "Venganza de {g}: {m}")),
    'cuenta_perdida': (
        ("{g} se rio en la cara de {p}: {m}", "{g} vuelve a amargar a {p}: {m}", "Otra espina para {p}: {g} gana {m}", "{p} se queda con las ganas: {g} gana {m}", "{g} le gana otra a {p}: {m}", "{p} no puede: {g} gana {m}"),
        ("{g} se rio al final: {m}", "Otra espina para {p}")),
    'cuenta_empate': (
        ("{a} y {b} siguen sin saludarse: {m}", "Ni amigos ni ganador: {a} {m} {b}", "{a} {m} {b}: la bronca sigue viva", "{a} y {b} dejan la cuenta abierta: {m}", "{a} y {b}, tablas con rencor: {m}"),
        ("Bronca sin ganador: {m}", "Empate con rencor ante {b}: {m}", "La cuenta sigue abierta: {m}")),
    'previa_clasico': (
        ("Se viene el clásico: {a} contra {b}", "Semana de clásico: {a} contra {b}", "Huele a clásico: {a} contra {b}", "Clásico a la vista: {a} contra {b}",
         "Nadie duerme: clásico contra {b}", "{a} ya piensa en el clásico contra {b}"),
        ("Se viene el clásico contra {b}", "Clásico contra {b}", "Se viene el clásico")),
    'previa_enemigo': (
        ("Hay cuentas pendientes: {a} contra {b}", "Se vuelven a ver las caras: {a} y {b}", "{a} contra {b}: aquí nadie olvida", "Saquen las cuentas: {a} contra {b}",
         "Viejos conocidos: {a} contra {b}"),
        ("Hay cuentas pendientes con {b}", "{a} espera a {b} con ganas", "Hay cuentas pendientes")),
    'rival_habla': (
        ("{n} manda un mensaje antes del partido", "{n} calienta la previa", "Habla {n}, el técnico de {a}", "{n} tira la primera piedra", "{n} abre fuego en la previa"),
        ("El DT de {a} manda un mensaje", "Habla el técnico rival")),
    # lo que dices en la rueda, cuando el diario no está ni a favor ni en contra: {q} es quien habla
    'dice_motivador': (("{q} levanta la moral del vestuario", "{q} enciende a los suyos", "{q} convoca a creer", "{q} toca la fibra del grupo", "{q} pone a todos a soñar"), ("{q} levanta la moral",)),
    'dice_provocador': (("{q} provoca a {p}", "{q} le tira un dardo a {p}", "{q} calienta el duelo con {p}", "{q} le pone picante a la semana", "{q} busca las cosquillas de {p}"), ("{q} provoca al rival",)),
    'dice_humilde': (("{q} pide humildad y respeto", "{q} baja la espuma", "{q} pide los pies en la tierra", "{q} no se cree más que nadie", "{q} le quita humo al asunto"), ("{q} pide humildad",)),
    'dice_agresivo': (("{q} promete un partido muy duro", "{q} avisa: habrá guerra", "{q} afila los dientes", "{q} promete pelear cada pelota", "{q} habla con el cuchillo entre los dientes"), ("{q} promete pelea",)),
    'dice_ironico': (("{q} responde con ironía", "{q} tira de humor", "{q} contesta con una sonrisa torcida", "{q} suelta la broma del día", "{q} se ríe de la pregunta"), ("{q} ironiza",)),
    'dice_diplomatico': (("{q} pide calma y respeto", "{q} no entra en polémicas", "{q} mide cada palabra", "{q} apaga el incendio", "{q} prefiere la mesura"), ("{q} pide calma",)),
    'dice_elogioso': (("{q} elogia a su plantel", "{q} se deshace en elogios", "{q} reparte flores", "{q} saca pecho por los suyos", "{q} aplaude a su gente"), ("{q} elogia al plantel",)),
    'dice_elogio_a': (("{q} elogia a {n}", "{q} se rinde ante {n}", "{q} saca la cara por {n}", "{q} pone a {n} por las nubes", "{q}: aplausos para {n}"), ("Elogios para {n}",)),
    'dice_evasivo': (("{q} evita responder", "{q} se sale por la tangente", "{q} esquiva la pregunta", "{q} juega al despiste", "{q} deja más dudas que respuestas"), ("{q} evita hablar",)),
    'dice_mercado': (("{q} habla del mercado", "{q} responde por el mercado", "{q} explica sus movimientos", "{q}, a examen por los fichajes", "{q} abre la carpeta de fichajes"), ("{q} habla del mercado",)),
}


def _escribir(formas, datos: dict) -> list:
    """[(huella, texto)] de las formas que tienen todos sus datos y caben enteras."""
    from alpha_football.noticias import MAX_TITULAR
    listas = []
    for f in formas:
        try:
            t = f.format(**datos)
        except KeyError:                # le falta un dato (llegó libre y no hay club de origen)
            continue
        if len(t) <= MAX_TITULAR:
            listas.append((zlib.crc32(f.encode()), t))
    return listas


def escoger(estado: dict, clave: str, formas, cortas=(), jugador: Any = None, cortos: Optional[dict] = None, pre: str = '', **datos) -> str:
    """El titular de `clave`: entre las formas que caben, una de las que hace más que no salen. `cortos`: los mismos
    datos abreviados, por si con los nombres enteros no cabe ninguna. `jugador`: si es una leyenda, van primero las
    formas donde cabe decirlo. `pre`: lo que va siempre delante («Confirmado: »)."""
    from alpha_football import noticias as N
    formas, cortas = tuple(pre + f for f in formas), tuple(pre + f for f in cortas)
    datos, cortos = ({k: str(v) for k, v in d.items() if v not in (None, '')} for d in (datos, cortos or {}))
    caben = []
    for d in (datos, {**datos, **cortos}):
        caben = _escribir(formas, d)
        if len(caben) < POCAS:
            caben += [x for x in _escribir(cortas, d) if x[0] not in {y[0] for y in caben}]
        if caben:
            break
    if not caben:
        return min((f.format_map(defaultdict(str, {**datos, **cortos})) for f in cortas or formas), key=len)
    nombres = [d[k] for k in 'gpabnetq' if k in d]                   # sin nombrar a nadie, solo si no hay de otra
    caben = [x for x in caben if any(y in x[1] for y in nombres)] or caben
    if jugador is not None:
        dichas = [(h, N.formas_con_fama(jugador, t)[0]) for h, t in caben]
        con_trato = [x for x, y in zip(dichas, caben) if x[1] != y[1]]
        caben = con_trato or caben
    dc = N._dc(estado)
    memoria = dc.get('titulares')
    if not isinstance(memoria, dict):
        memoria = dc['titulares'] = {}
    usadas = [h for h in memoria.get(clave) or [] if isinstance(h, int)]
    recientes = usadas[-int(len(caben) * DESCANSO):] if int(len(caben) * DESCANSO) else []
    frescas = [x for x in caben if x[0] not in recientes] or caben
    veces = memoria['n'] = N._entero(memoria.get('n'), 0) + 1
    huella, texto = random.Random(f"{clave}|{veces}|{texto_semilla(datos)}").choice(frescas)
    memoria[clave] = [h for h in usadas if h != huella][-30:] + [huella]
    return texto


def texto_semilla(datos: dict) -> str:
    return '|'.join(datos[k] for k in sorted(datos))


def elegir(estado: dict, clave: str, jugador: Any = None, cortos: Optional[dict] = None, pre: str = '', **datos) -> str:
    formas, cortas = BANCO[clave]
    return escoger(estado, clave, formas, cortas, jugador, cortos, pre, **datos)


def cita(texto: str, espacio: int) -> str:
    """La primera frase entera de `texto` (de cuatro palabras o más) que quepa en `espacio` con sus comillas; '' si ninguna."""
    for f in re.split(r'(?<=[.!?…])\s+', str(texto or '').strip()):
        f = f[:-1] if f.endswith('.') else f
        if len(f.split()) >= 4 and len(f) + 2 <= espacio:
            return f"«{f}»"
    return ''


def con_cita(estado: dict, quienes, texto: str) -> list:
    """Los titulares posibles «quien: «frase»» con lo que se dijo de verdad."""
    from alpha_football.noticias import MAX_TITULAR
    return [f"{q}: {c}" for q in quienes if (c := cita(texto, MAX_TITULAR - len(q) - 2))]
