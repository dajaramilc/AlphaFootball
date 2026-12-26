# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Rescate del presidente en lugar de venta forzada.
Lógica pura (sin pygame). Todo el estado se guarda como JSON puro en
datos_carrera['rescate'][nombre_club], atado al club. En torneo libre y retos
no se aplica. Compatible con partidas viejas que ya tengan jornadas_en_rojo.
"""
from __future__ import annotations

import logging
import random
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Constantes de negocio del sistema de rescate
JORNADAS_AVISO = 3
JORNADAS_RESCATE = 4
JORNADAS_SUELDO_PRESTAMO = 4
REDONDEO_PRESTAMO = 100_000           # redondeo hacia arriba a 0,1 M
CUOTAS_INICIALES = 20
CUOTAS_PLAN = 30
VENTANA_REINCIDENCIA_TEMP = 3         # 3 temporadas para contar rescates seguidos
JORNADAS_ULTIMATUM = 5
JORNADAS_LIMITE_RESPUESTA = 3
JORNADAS_RECIEN_LLEGADO = 8

# Cambios de confianza por respuesta al mensaje de rescate
CONF_SIN_RESPUESTA = -8
CONF_ASUMIR = -3
CONF_PLAN = -5
CONF_PLAN_ROTO = -15
CONF_CULPAR_BIEN = 0
CONF_CULPAR_MAL = -14

EVENTO_ID = 'rescate_presidente'
OPCIONES_RESPUESTA = (
    "Asumir la culpa",
    "Prometer un plan",
    "Culpar a otro",
)

# ════════════════════════════════════════════════════════════ bancos de mensajes del presidente
# Sin guiones largos, español neutro latino, tono seco y gracioso con cifras reales.
# Mínimo 6 textos por escalón de aviso y por causa, sin repetir hasta agotarlos.

AVISOS_ROJO = {
    1: (
        "Míster, la caja cerró en {saldo}. Apenas es la primera fecha en rojo, así que todavía contesto el teléfono de buenas. Acomoda esto antes de que me toque firmar papeles.",
        "Hoy miré el extracto y vi {saldo}. Primera jornada en números rojos. No voy a hacer drama todavía, pero empieza a vender o a bajar gastos antes de la jornada 4.",
        "Estamos en {saldo}. Es la primera fecha en rojo y quiero creer que fue un tropiezo. Quedan {faltan} jornadas para salir de ahí sin que yo tenga que meter la mano.",
        "La cuenta amaneció en {saldo}. Todavía nos quedan {faltan} fechas de margen antes de pedir prestado. Aprovecha ahora, que el banco cobra caro y yo tengo poca paciencia.",
        "Míster, {saldo} en caja. Primera llamada de atención y va sin gritos. Haz caja o recorta antes de que esto escale.",
        "Acabo de ver un menos adelante del saldo: {saldo}. Es la primera fecha así. Tienes {faltan} jornadas para dar vuelta a las cuentas.",
    ),
    2: (
        "Segunda jornada seguida en rojo y ya vamos en {saldo}. La semana pasada te avisé con calma; esta vez ya saqué la calculadora. Quedan {faltan} fechas.",
        "Dos fechas seguidas en negativo ({saldo}). El contador ya no me saluda y yo estoy a punto de imitarte el gesto. Haz algo antes de {faltan} jornadas.",
        "Seguimos en rojo: {saldo}. Ya van dos jornadas así y la caja no se llena sola. Te quedan {faltan} fechas para evitar un rescate.",
        "Míster, otra fecha en rojo ({saldo}). Esto dejó de ser un susto y empezó a parecer costumbre. Mueve la plantilla antes de que pasen {faltan} fechas.",
        "Dos jornadas al hilo mirando números rojos: {saldo}. Si seguimos así en {faltan} fechas voy a tener que pedir plata con mi firma, y no te va a gustar el trato.",
        "La cuenta sigue sangrando ({saldo}), segunda fecha seguida. Vende, recorta o inventa algo en las próximas {faltan} jornadas.",
    ),
    3: (
        "Tercera jornada en rojo y estamos en {saldo}. Si la próxima fecha seguimos igual, me toca pedir prestado y cerrar el grifo. Último aviso.",
        "Míster, {saldo} y ya van tres fechas en negativo. A la siguiente entro yo con préstamo, condiciones y cero ganas de sonreír. Te queda 1 jornada.",
        "Tres fechas seguidas en rojo ({saldo}). Ya tengo el lapicero encima del pagaré. Sal de negativo en la próxima jornada o atente a las reglas del rescate.",
        "No me hagas firmar deudas por gusto: {saldo}, tercera fecha en rojo. Una jornada más así y tomo el control de la chequera.",
        "Tercer aviso y no habrá cuarto. La caja marca {saldo}. Si en la próxima fecha no estamos en positivo, entra el rescate y se acabó gastar libre.",
        "Míster, tres jornadas seguidas en negativo ({saldo}). El banco ya me tutea. Tienes exactamente una fecha para evitar el rescate.",
    ),
}

REGAIN_CAUSA = {
    'fichajes': (
        "Gastaste {gasto} en fichajes, incluido {caro}, y ayer me tocó pedir prestado para pagar la luz. La próxima vez que te guste un jugador, cómprate la camiseta.",
        "Entre {caro} y el resto del mercado se fueron {gasto}. Hoy tuve que salir a buscar {monto} para que no nos corten el agua. A ver si los goles pagan intereses.",
        "Saliste de compras por {gasto} con {caro} a la cabeza y dejaste la caja vacía. Acabo de firmar {monto} para tapar el hueco que dejaste.",
        "Muy lindo presentar a {caro}, pero los {gasto} en fichajes nos mandaron al rojo. Me tocó conseguir {monto} de urgencia para seguir abiertos.",
        "Míster, invertiste {gasto} en refuerzos, con {caro} como estrella del recibo, y al día siguiente no había ni para los sueldos. Conseguí {monto}, pero el crédito se acaba.",
        "Tanto mirar el mercado nos costó {gasto}, sobre todo por {caro}. Ahora debo explicar en la junta por qué pedí {monto} prestados.",
    ),
    'sueldos': (
        "Tenemos nómina de campeón y tabla de media semana. Firmé una deuda de {monto} con mi nombre. Que valga la pena.",
        "Pagamos {masa} al año en sueldos con ingresos de {ingresos}. Las cuentas no mienten: tuve que pedir {monto} para cubrir la nómina.",
        "La planilla nos come {masa} por temporada mientras entran {ingresos}. Puse {monto} de rescate para pagar sueldos, así que empieza a soltar contratos caros.",
        "Míster, nuestra nómina de {masa} no cuadra con {ingresos} de ingresos. Acabo de conseguir {monto} para que el plantel cobre al día.",
        "Cada fecha los sueldos nos arrancan un pedazo que no tenemos ({masa} contra {ingresos}). Conseguí {monto} prestados para sostener el barco.",
        "Entre primas y sueldos sumamos {masa} al año y solo entran {ingresos}. Pedí {monto} de rescate antes de que el vestuario nos haga huelga.",
    ),
    'obras': (
        "El estadio quedó precioso. Lástima que no haya con qué prender las luces.",
        "Gastaste {gasto} en obras de la ciudad deportiva y nos dejaste sin efectivo. Pedí {monto} prestados para que no nos embarguen el cemento.",
        "Muy bonita la inversión de {gasto} en infraestructura, pero los ladrillos no pagan sueldos. Conseguí {monto} y desde hoy no se pone un ladrillo más.",
        "Míster, {gasto} en obras nos secaron la cuenta. Acabo de firmar {monto} de rescate y las obras nuevas quedan frenadas hasta que paguemos.",
        "Primero había que pagar la nómina y después remodelar ({gasto} en obras). Conseguí {monto} para tapar el agujero; lo empezado sigue, pero nada nuevo.",
        "Las obras costaron {gasto} y la caja se fue a pique. Me tocó conseguir {monto} prestados para mantener el club andando.",
    ),
    'resultados': (
        "Perder cuesta puntos. También cuesta taquilla, y esa la acabo de pagar yo.",
        "La gente no paga boleta para sufrir, y con esta racha la taquilla se cayó a {taquilla}. Tuve que pedir {monto} para cubrir el hueco.",
        "Vamos en el puesto {puesto} y las gradas están medio vacías. La falta de resultados nos secó la taquilla y me tocó firmar {monto} de rescate.",
        "Cada derrota nos vacía el estadio y la billetera (apenas {taquilla} de taquilla). Conseguí {monto} prestados, pero empieza a ganar partidos.",
        "Míster, con el equipo en el puesto {puesto} nadie quiere pasar por boletería. Puse {monto} de rescate para aguantar mientras levantas esto.",
        "Los malos resultados se sienten primero en la tabla y después en la caja ({taquilla} de taquilla). Firmé {monto} para que el club no se hunda.",
    ),
    'compensacion': (
        "Entre indemnizaciones y salidas pagamos {gasto} para ver gente irse por la puerta. Ahora me tocó pedir {monto} para pagarle a los que se quedaron.",
        "Pagar {gasto} en compensaciones nos dejó la cuenta en los huesos. Acabo de conseguir {monto} de rescate; la próxima vez piénsalo dos veces antes de rescindir.",
        "Salimos a regalar {gasto} en finiquitos y la caja no aguantó. Firmé un préstamo de {monto} para cubrir el descalabro.",
        "Míster, {gasto} en indemnizaciones nos tiraron al rojo. Ya puse {monto} sobre la mesa, pero aquí no se vuelve a botar plata así.",
        "Nos costó {gasto} despedir y liberar contratos, y ahora la factura la pago yo con {monto} prestados. Menos impulsos y más calculadora.",
        "Cada rescisión tiene precio y esta vez fueron {gasto}. Tuve que pedir {monto} para que el club siga respirando.",
    ),
    'recien_llegado': (
        "Sé que este hueco no lo cavaste tú. Pero la pala ahora es tuya.",
        "Recién llegas y ya heredaste este incendio en la caja. Conseguí {monto} para darte aire, pero te toca sacarnos de aquí.",
        "No te voy a culpar por el desastre que encontraste al llegar. Igual tuve que pedir {monto} prestados y las restricciones corren desde hoy.",
        "Míster, llevas pocas fechas aquí y el problema venía de antes. Firmé {monto} de rescate para estabilizar el club; confío en que lo ordenes.",
        "Te tocó bailar con la cuenta en rojo apenas te sentaste en el banco. Puse {monto} para empezar en positivo, ahora demuestra por qué te trajimos.",
        "El desorden ya estaba cuando firmaste tu contrato, lo sé. Pero los {monto} que acabo de pedir los tenemos que devolver juntos.",
    ),
    'reincidente': (
        "Ya tuvimos esta charla. La vez pasada fui amable.",
        "Otra vez en rojo y otra vez yo pidiendo prestado ({monto}). Si esto fuera costumbre en tu casa, ya te habrían quitado las llaves.",
        "Segundo rescate con el mismo club y me sale más caro cada vez ({monto}). Esta vez el cinturón va más apretado y no subes un sueldo al renovar.",
        "Míster, parece que no aprendiste nada de la primera vez. Puse otros {monto}, se suman a la cuenta y se acabaron los aumentos de salario.",
        "Dos veces rescatando la caja en tan poco tiempo me deja mal parado ante los socios. Entran {monto} más a la deuda, pero ni se te ocurra repetir.",
        "Te salvé una vez y volviste directo al mismo pozo. Conseguí {monto} con recargo más duro. A la próxima no habrá préstamo.",
    ),
    'general': (
        "La caja no aguantó más y me tocó salir a pedir {monto} con mi firma. No me hagas arrepentirme de haberte dado las llaves del club.",
        "Cuatro fechas seguidas en rojo y el banco ya preguntaba por nosotros. Conseguí {monto} de rescate para volver a cero y cubrir cuatro fechas de sueldos.",
        "Míster, las cuentas se nos fueron de las manos. Acabo de meter {monto} prestados en la caja para que el club siga funcionando.",
        "No me gusta deberle a nadie, y menos {monto}. Pero era esto o dejar al plantel sin cobrar. Ahora toca ser ordenados.",
        "Firmé un préstamo de {monto} para sacarnos del rojo. A partir de hoy cada dólar se mira con lupa.",
        "Aquí tienes {monto} para respirar, pero no es un regalo. Vamos a devolver hasta el último peso y mientras tanto se acabaron los lujos.",
    ),
}

TEXTOS_ULTIMATUM = (
    "Míster, ya no hay plata ni quien nos preste. Tienes {n} jornadas para salir del rojo o damos por terminado tu ciclo.",
    "Se acabó el crédito del club y se acabó mi paciencia. Si en {n} jornadas la caja no vuelve a positivo, te vas.",
    "No puedo firmar un pagaré más por ti. Tienes exactamente {n} fechas para poner el saldo en cero o arriba; si no, hay despido.",
    "El banco cerró la puerta y la junta me exige resultados en la caja. {n} jornadas para salir del rojo o buscamos otro técnico.",
    "Ya te rescatamos todo lo que se podía. Ahora te toca solo: {n} fechas para salir de números rojos o rescisión inmediata.",
    "Última oportunidad real, sin préstamos de por medio. Sal del rojo en {n} jornadas o el cargo queda vacante.",
)

TEXTOS_VESTUARIO_ATRASO = (
    "Míster, en el vestuario se corre la voz de que tocó correr la cuota del presidente porque no alcanzaba la caja. Ojalá no nos pase a los sueldos.",
    "Profe, los muchachos preguntan si el club está bien de plata. Se supo que se atrasó la cuota del rescate y el grupo anda inquieto.",
    "Míster, se lo digo de frente: el vestuario escuchó que se postergó el pago del préstamo del club. Conviene mandar tranquilidad pronto.",
    "Profe, varios compañeros comentan en el camerino que la cuota del rescate se corrió para la otra fecha. Solo quería avisarle cómo está el ambiente.",
    "Míster, cuando se atrasa una cuota en la oficina, en el vestuario empiezan los rumores. El grupo está atento a cómo sigue la caja.",
    "Profe, le aviso como referente del grupo: se filtró que no alcanzó para la cuota del presidente esta fecha. La gente espera que todo se ordene.",
)

PREGUNTAS_PRENSA_DEUDA = (
    {
        'texto': "El club sigue pagando {deuda} del rescate del presidente. ¿Esa deuda condiciona su trabajo en {club}?",
        'respuestas': {
            'humilde': "Claro que pesa, pero trabajamos con lo que tenemos y sin excusas.",
            'diplomatico': "La directiva hizo un esfuerzo grande y nos toca responder en la cancha.",
            'provocador': "En la cancha juegan once contra once, no los estados contables.",
            'evasivo': "De números habla la oficina. Yo solo pienso en el próximo partido.",
        },
    },
    {
        'texto': "Con {deuda} pendientes por el rescate y sin poder gastar libre, ¿alcanza esta plantilla para pelear?",
        'respuestas': {
            'motivador': "Alcanza y sobra. Este grupo tiene hambre y lo va a demostrar.",
            'humilde': "Es un reto duro, pero confío en sacar el máximo de cada jugador.",
            'diplomatico': "Respetamos las reglas financieras del club y confiamos en el plantel.",
            'ironico': "Menos mal que correr y meter goles todavía es gratis.",
        },
    },
    {
        'texto': "La deuda del rescate ({deuda}) sigue abierta en {club}. ¿Le preocupa no poder reforzarse con normalidad?",
        'respuestas': {
            'humilde': "Primero hay que sanear la casa. Después ya pensaremos en fichajes.",
            'motivador': "Los mejores refuerzos los tengo entrenando todos los días acá.",
            'agresivo': "Dejen de hablar de la billetera y miren cómo compite este equipo.",
            'evasivo': "Cuando haya novedades de mercado, el club las comunicará.",
        },
    },
)


# ════════════════════════════════════════════════════════════ helpers de estado

def activo(estado: Optional[dict]) -> bool:
    """True solo en modo carrera con club y liga (nunca en torneo libre ni retos)."""
    if not isinstance(estado, dict):
        return False
    if estado.get('torneo_libre') or estado.get('reto_partido'):
        return False
    return estado.get('mi_equipo') is not None and estado.get('liga') is not None


def modo_economia(estado: Optional[dict]) -> str:
    """'holgada', 'realista' o 'estricta' según datos_carrera.get('economia')."""
    try:
        dc = (estado or {}).get('datos_carrera') or {}
        m = str(dc.get('economia') or 'holgada').strip().lower()
        return m if m in ('holgada', 'realista', 'estricta') else 'holgada'
    except Exception as error:
        logger.error(f"rescate: no se pudo leer el modo de economía: {error}")
        return 'holgada'


def _club_nombre(estado: dict) -> str:
    return str(getattr(estado.get('mi_equipo'), 'nombre', '') or '')


def _temporada(estado: dict) -> int:
    return int(estado.get('temporada', 1) or 1)


def _jornada(estado: dict) -> int:
    return int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1)


def _dinero(monto: int) -> str:
    """Formato corto consistente con la UI ($12.4M, $850K, −$3.0M)."""
    v = int(monto or 0)
    signo = "−" if v < 0 else ""
    v = abs(v)
    if v >= 999_500:
        return f"{signo}${v / 1_000_000:.1f}M"
    return f"{signo}${v / 1000:.0f}K" if v else "$0"


def _reg_por_defecto() -> dict:
    return {
        'deuda': 0,
        'recargo_perdonable': 0,
        'cuotas_restantes': 0,
        'temporada_pedido': 0,
        'bolsa_ventas': 0,
        'historial': [],
        'bloqueo_sueldo': False,
        'plan_prometido': False,
        'plan_incumplido': False,
        'ultimatum': None,
        'atraso_avisado': False,
        'usados': {},
        'jornadas_club': 0,
        'ultimo_pago': None,
    }


def _datos_club(estado: dict, crear: bool = False) -> Optional[dict]:
    """Registro JSON del club actual dentro de datos_carrera['rescate']."""
    if not activo(estado):
        return None
    club = _club_nombre(estado)
    if not club:
        return None
    dc = estado.setdefault('datos_carrera', {}) if crear else (estado.get('datos_carrera') or {})
    mapa = dc.get('rescate')
    if not isinstance(mapa, dict):
        if not crear:
            return None
        mapa = dc['rescate'] = {}
    reg = mapa.get(club)
    if not isinstance(reg, dict):
        if not crear:
            return None
        reg = mapa[club] = _reg_por_defecto()
    else:
        for k, v in _reg_por_defecto().items():
            if k not in reg:
                reg[k] = dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v
    return reg


def _elegir_texto(reg: dict, clave: str, pool: tuple, rng: Optional[random.Random] = None) -> str:
    """Elige un texto de `pool` sin repetir índices hasta agotar todos."""
    azar = rng or random.Random()
    usados = reg.setdefault('usados', {}).setdefault(clave, [])
    disponibles = [i for i in range(len(pool)) if i not in usados]
    if not disponibles:
        usados.clear()
        disponibles = list(range(len(pool)))
    idx = azar.choice(disponibles)
    usados.append(idx)
    return pool[idx]


def _ajustar_confianza(estado: dict, delta: int) -> int:
    """Ajusta confianza en [0, 100] de forma segura y devuelve el cambio real."""
    try:
        from alpha_football import directiva as D
        antes = int(D.confianza(estado))
        nuevo = max(0, min(100, antes + int(delta)))
        estado.setdefault('datos_carrera', {})['confianza'] = nuevo
        return nuevo - antes
    except Exception as error:
        logger.error(f"rescate: no se pudo ajustar la confianza ({delta}): {error}")
        return 0


def _rescates_recientes(reg: dict, temporada: int) -> list:
    """Rescates del mismo club en las últimas 3 temporadas (incluida la actual)."""
    hist = reg.get('historial') or []
    return [int(t) for t in hist if int(temporada) - int(t) < VENTANA_REINCIDENCIA_TEMP]


def _max_rescates(estado: dict) -> int:
    """En modo estricta solo hay 1 rescate (el 2.º es ultimátum); en holgada/realista hay 2 (el 3.º es ultimátum)."""
    return 1 if modo_economia(estado) == 'estricta' else 2


def _tasa_recargo(estado: dict, numero_rescate: int) -> float:
    """Recargo del rescate según modo de economía y si es el 1.º o el 2.º."""
    modo = modo_economia(estado)
    if modo == 'holgada':
        return 0.0
    if modo == 'estricta':
        return 0.20
    # modo 'realista': 10 % en el primero, 20 % en el segundo
    return 0.20 if numero_rescate >= 2 else 0.10


# ════════════════════════════════════════════════════════════ consultas públicas

def tiene_deuda(estado: Optional[dict]) -> bool:
    """True si el club actual del usuario debe dinero por un rescate del presidente."""
    try:
        reg = _datos_club(estado, crear=False) if isinstance(estado, dict) else None
        return bool(reg and int(reg.get('deuda', 0) or 0) > 0)
    except Exception as error:
        logger.error(f"rescate: no se pudo consultar tiene_deuda: {error}")
        return False


def ultimatum_activo(estado: Optional[dict]) -> Optional[dict]:
    """Devuelve el dict de ultimátum financiero si está activo para el club actual; si no, None."""
    try:
        reg = _datos_club(estado, crear=False) if isinstance(estado, dict) else None
        ult = (reg or {}).get('ultimatum')
        return ult if isinstance(ult, dict) and ult.get('activo') else None
    except Exception as error:
        logger.error(f"rescate: no se pudo consultar ultimatum_activo: {error}")
        return None


def cuota_actual(estado: dict) -> int:
    """Valor de la próxima cuota (sin perder pesos por redondeo: la última paga el resto exacto)."""
    reg = _datos_club(estado, crear=False)
    if not reg:
        return 0
    deuda = int(reg.get('deuda', 0) or 0)
    if deuda <= 0:
        return 0
    cuotas = max(1, int(reg.get('cuotas_restantes', 1) or 1))
    return deuda if cuotas <= 1 else max(1, deuda // cuotas)


def costo_liquidacion(estado: dict) -> tuple[int, bool]:
    """(monto_a_pagar_hoy, sin_recargo): si se paga antes de cerrar la temporada en que se pidió, sin recargo."""
    reg = _datos_club(estado, crear=False)
    if not reg:
        return 0, False
    deuda = int(reg.get('deuda', 0) or 0)
    if deuda <= 0:
        return 0, False
    recargo_p = int(reg.get('recargo_perdonable', 0) or 0)
    misma_temp = int(reg.get('temporada_pedido', 0) or 0) == _temporada(estado)
    if misma_temp and recargo_p > 0:
        return max(0, deuda - min(deuda, recargo_p)), True
    return deuda, False


def bolsa_ventas(estado: dict) -> int:
    """Dinero disponible en la cuenta aparte de ventas desde el rescate."""
    reg = _datos_club(estado, crear=False)
    return max(0, int((reg or {}).get('bolsa_ventas', 0) or 0))


def info(estado: Optional[dict]) -> dict:
    """Resumen completo para Finanzas UI y pruebas."""
    vacio = {
        'activo': False, 'deuda': 0, 'cuota': 0, 'cuotas_restantes': 0,
        'bolsa_ventas': 0, 'pago_hoy': 0, 'sin_recargo': False,
        'bloqueo_sueldo': False, 'ultimatum': None, 'rescates_recientes': 0,
        'max_rescates': _max_rescates(estado) if isinstance(estado, dict) else 2,
    }
    try:
        if not isinstance(estado, dict) or not activo(estado):
            return vacio
        reg = _datos_club(estado, crear=False)
        if not reg:
            return vacio
        deuda = int(reg.get('deuda', 0) or 0)
        pago_hoy, sin_rec = costo_liquidacion(estado)
        return {
            'activo': deuda > 0,
            'deuda': deuda,
            'cuota': cuota_actual(estado),
            'cuotas_restantes': int(reg.get('cuotas_restantes', 0) or 0) if deuda > 0 else 0,
            'bolsa_ventas': max(0, int(reg.get('bolsa_ventas', 0) or 0)),
            'pago_hoy': pago_hoy,
            'sin_recargo': sin_rec,
            'bloqueo_sueldo': bool(reg.get('bloqueo_sueldo')) and deuda > 0,
            'ultimatum': ultimatum_activo(estado),
            'rescates_recientes': len(_rescates_recientes(reg, _temporada(estado))),
            'max_rescates': _max_rescates(estado),
        }
    except Exception as error:
        logger.error(f"rescate: error armando info: {error}")
        return vacio


# ════════════════════════════════════════════════════════════ bloqueos y restricciones

def motivo_bloqueo_fichaje(estado: Optional[dict], precio: int) -> str:
    """Motivo que impide fichar por precio > bolsa_ventas mientras haya deuda de rescate ('' si se puede)."""
    try:
        if not isinstance(estado, dict) or not tiene_deuda(estado):
            return ""
        precio = int(precio or 0)
        if precio <= 0:
            return ""
        reg = _datos_club(estado, crear=False) or {}
        deuda = int(reg.get('deuda', 0) or 0)
        bolsa = max(0, int(reg.get('bolsa_ventas', 0) or 0))
        if precio > bolsa:
            return (f"Rescate pendiente ({_dinero(deuda)}): solo fichas con lo que entró por ventas "
                    f"({_dinero(bolsa)} disponibles).")
        return ""
    except Exception as error:
        logger.error(f"rescate: error en motivo_bloqueo_fichaje: {error}")
        return ""


def descontar_fichaje(estado: dict, precio: int) -> None:
    """Descuenta el monto pagado de la cuenta aparte de ventas cuando se ficha teniendo deuda."""
    try:
        if not tiene_deuda(estado) or int(precio or 0) <= 0:
            return
        reg = _datos_club(estado, crear=False)
        if reg is not None:
            reg['bolsa_ventas'] = max(0, int(reg.get('bolsa_ventas', 0) or 0) - int(precio))
    except Exception as error:
        logger.error(f"rescate: error al descontar fichaje de bolsa_ventas: {error}")


def motivo_bloqueo_obra(estado: Optional[dict]) -> str:
    """Mientras haya deuda de rescate no se pueden empezar obras nuevas (las que van siguen)."""
    try:
        if not isinstance(estado, dict) or not tiene_deuda(estado):
            return ""
        reg = _datos_club(estado, crear=False) or {}
        deuda = int(reg.get('deuda', 0) or 0)
        return f"Deuda del rescate ({_dinero(deuda)}): no puedes empezar obras nuevas hasta pagarla."
    except Exception as error:
        logger.error(f"rescate: error en motivo_bloqueo_obra: {error}")
        return ""


def motivo_bloqueo_sueldo(estado: Optional[dict], jugador: Any, salario_nuevo: int) -> str:
    """En el segundo rescate no puedes subir sueldos al renovar mientras debas."""
    try:
        if not isinstance(estado, dict) or not tiene_deuda(estado):
            return ""
        reg = _datos_club(estado, crear=False) or {}
        if not reg.get('bloqueo_sueldo'):
            return ""
        actual = int(getattr(jugador, 'salario', 0) or 0)
        if int(salario_nuevo or 0) > actual > 0:
            deuda = int(reg.get('deuda', 0) or 0)
            return (f"Segundo rescate ({_dinero(deuda)}): no puedes subir el sueldo sobre "
                    f"${actual:,} hasta saldar la deuda.")
        return ""
    except Exception as error:
        logger.error(f"rescate: error en motivo_bloqueo_sueldo: {error}")
        return ""


def aplicar_venta(estado: dict, neto: int) -> tuple[int, int, bool]:
    """Al cobrar una venta mientras hay deuda de rescate: la mitad del neto va a la deuda y el resto
    entra a la cuenta aparte de ventas (bolsa_ventas). Devuelve (abono_deuda, a_bolsa, saldada)."""
    try:
        neto = max(0, int(neto or 0))
        if not tiene_deuda(estado) or neto <= 0:
            return 0, 0, False
        reg = _datos_club(estado, crear=False)
        if not reg:
            return 0, 0, False
        deuda = int(reg.get('deuda', 0) or 0)
        mitad = neto // 2
        abono = min(deuda, mitad)
        if abono <= 0:
            return 0, 0, False
        mi = estado.get('mi_equipo')
        if mi is not None:
            mi.balance = int(mi.balance) - abono
        reg['deuda'] = max(0, deuda - abono)
        from alpha_football import finanzas as F
        F.anotar_movimiento(estado, "Abono al préstamo del presidente (venta)", -abono, 'rescate')
        saldada = reg['deuda'] <= 0
        if saldada:
            _finalizar_deuda(estado, reg, "con el ingreso de una venta")
            return abono, 0, True
        disponible = neto - abono
        reg['bolsa_ventas'] = int(reg.get('bolsa_ventas', 0) or 0) + disponible
        return abono, disponible, False
    except Exception as error:
        logger.error(f"rescate: error aplicando venta a la deuda: {error}", exc_info=True)
        return 0, 0, False


# ════════════════════════════════════════════════════════════ diagnóstico de causa real

def _diagnosticar_causa(estado: dict, reg: dict, capital: int, numero_rescate: int) -> tuple[str, dict]:
    """Analiza los movimientos reales de la temporada para construir el regaño con cifras reales."""
    from alpha_football import finanzas as F
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    temporada = _temporada(estado)
    lib = F.libro_de(estado, temporada) or F.libro(estado)
    trans = [t for t in F.transacciones(estado) if int(t.get('temporada', 0) or 0) == temporada]

    masa = F.masa_salarial(mi, estado) if mi is not None else 0
    ing_esp = F.ingresos_esperados(
        mi, getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1
    ) if (mi is not None and liga is not None) else 1

    # Fichaje más caro de la temporada (de transacciones o historial_pases)
    gasto_fichajes = int(lib.get('fichajes', 0) or 0)
    caro_nombre, caro_monto = "tu último refuerzo", 0
    for h in (estado.get('datos_carrera') or {}).get('historial_pases') or []:
        if (h.get('propio') and int(h.get('temporada', 0) or 0) == temporada
                and h.get('a') == getattr(mi, 'nombre', '') and int(h.get('monto', 0) or 0) > caro_monto):
            caro_monto = int(h['monto'])
            caro_nombre = str(h.get('jugador') or caro_nombre)
    if caro_monto == 0:
        for t in trans:
            if t.get('clave') == 'fichajes' and abs(int(t.get('importe', 0) or 0)) > caro_monto:
                caro_monto = abs(int(t['importe']))
                con = str(t.get('concepto') or '')
                if 'Fichaje de ' in con:
                    caro_nombre = con.split('Fichaje de ', 1)[1].split(' (', 1)[0].strip()

    # Compensaciones / rescisiones / finiquitos
    gasto_comp = sum(
        abs(int(t.get('importe', 0) or 0)) for t in trans
        if int(t.get('importe', 0) or 0) < 0 and any(
            pal in str(t.get('concepto', '')).lower()
            for pal in ('indemniz', 'rescisi', 'finiquit', 'liber', 'compensa', 'despido')
        )
    )
    gasto_obras = int(lib.get('obras', 0) or 0)
    taquilla = int(lib.get('taquilla', 0) or 0)

    # Puesto en tabla y racha reciente
    puesto = 1
    total_eq = 20
    if liga is not None and mi is not None and getattr(liga, 'equipos', None):
        orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
        total_eq = len(orden)
        puesto = next((i + 1 for i, e in enumerate(orden) if e is mi or e.id == mi.id), total_eq)
    ult = list((estado.get('datos_carrera') or {}).get('ult_res') or [])[-4:]
    malos_res = ult.count('P') >= 2 or (puesto > max(4, total_eq // 2) and len(ult) >= 3)

    datos = {
        'monto': _dinero(capital),
        'saldo': _dinero(int(getattr(mi, 'balance', 0) or 0)),
        'gasto': _dinero(max(gasto_fichajes, gasto_obras, gasto_comp)),
        'caro': caro_nombre,
        'masa': _dinero(masa),
        'ingresos': _dinero(ing_esp),
        'taquilla': _dinero(taquilla),
        'puesto': puesto,
    }

    # Prioridad de causa según lo ocurrido realmente
    if numero_rescate >= 2:
        return 'reincidente', datos
    clubes_dir = (estado.get('datos_carrera') or {}).get('clubes_dirigidos') or []
    cambio_reciente = bool(clubes_dir and clubes_dir[-1].get('a') == _club_nombre(estado))
    jornadas_club = int(reg.get('jornadas_club', 0) or 0)
    if jornadas_club < JORNADAS_RECIEN_LLEGADO and (cambio_reciente or (gasto_fichajes == 0 and gasto_obras == 0 and gasto_comp == 0)):
        return 'recien_llegado', datos
    if gasto_comp > 0 and gasto_comp >= max(gasto_fichajes, gasto_obras, int(capital * 0.15)):
        datos['gasto'] = _dinero(gasto_comp)
        return 'compensacion', datos
    if gasto_fichajes > 0 and gasto_fichajes >= max(gasto_obras, int(capital * 0.20)):
        datos['gasto'] = _dinero(gasto_fichajes)
        return 'fichajes', datos
    if gasto_obras > 0 and gasto_obras >= int(capital * 0.15):
        datos['gasto'] = _dinero(gasto_obras)
        return 'obras', datos
    if ing_esp > 0 and masa > int(ing_esp * 0.75):
        return 'sueldos', datos
    if malos_res:
        return 'resultados', datos
    return 'general', datos


# ════════════════════════════════════════════════════════════ noticias y mensajes

def _publicar_noticia(estado: dict, titular: str, cuerpo: str, importancia: int = 4) -> None:
    try:
        from alpha_football import correo as C, noticias
        mi = estado.get('mi_equipo')
        noticias.publicar(
            estado, 'economia', titular, cuerpo,
            importancia=importancia,
            equipos=[mi] if mi is not None else (),
            accion=C.accion('finanzas_screen', "VER FINANZAS"),
        )
    except Exception as error:
        logger.error(f"rescate: no se pudo publicar la noticia de economía: {error}")


def _comentario_vestuario_atraso(estado: dict, reg: dict, rng: Optional[random.Random] = None) -> None:
    """Si una cuota se corre por falta de caja, un referente del plantel comenta el ambiente."""
    if reg.get('atraso_avisado'):
        return
    try:
        from alpha_football import correo as C
        mi = estado.get('mi_equipo')
        jugadores = list(getattr(mi, 'jugadores', []) or [])
        if not jugadores:
            return
        referente = None
        try:
            from alpha_football import capitan
            referente = capitan.de(mi)
        except Exception as error_cap:
            logger.debug(f"rescate: sin capitán para comentario de vestuario: {error_cap}")
        if referente is None:
            referente = max(jugadores, key=lambda j: (getattr(j, 'personalidad', '') == 'lider', int(getattr(j, 'overall', 0) or 0)))
        texto = _elegir_texto(reg, 'vestuario_atraso', TEXTOS_VESTUARIO_ATRASO, rng)
        C.enviar(
            estado, 'jugador',
            f"{referente.nombre_completo}: rumor por la cuota",
            f"{texto}\n{referente.nombre_completo}",
            C.accion('finanzas_screen', "VER FINANZAS"),
            jugador=referente,
        )
        reg['atraso_avisado'] = True
    except Exception as error:
        logger.error(f"rescate: no se pudo enviar el comentario del vestuario: {error}")


def _finalizar_deuda(estado: dict, reg: dict, como: str) -> None:
    """Limpia la deuda saldada y publica la noticia de economía."""
    mi = estado.get('mi_equipo')
    reg['deuda'] = 0
    reg['recargo_perdonable'] = 0
    reg['cuotas_restantes'] = 0
    reg['bolsa_ventas'] = 0
    reg['bloqueo_sueldo'] = False
    reg['plan_prometido'] = False
    reg['plan_incumplido'] = False
    reg['atraso_avisado'] = False
    club = getattr(mi, 'nombre', 'Tu club')
    _publicar_noticia(
        estado,
        f"{club} salda la deuda del presidente",
        f"{club} terminó de pagar el rescate del presidente ({como}). Se levantan las restricciones de fichajes y obras.",
        importancia=3,
    )
    try:
        from alpha_football import correo as C
        C.enviar(
            estado, 'presidente',
            "Deuda saldada",
            f"Listo, míster: la cuenta del rescate quedó en cero ({como}). Ya puedes fichar y empezar obras con normalidad. Intenta no volver a llamarme para esto.",
            C.accion('finanzas_screen', "VER FINANZAS"),
        )
    except Exception as error:
        logger.error(f"rescate: no se pudo avisar la cancelación de la deuda: {error}")


# ════════════════════════════════════════════════════════════ pago total (botón en Finanzas)

def pagar_todo(estado: dict) -> tuple[bool, str]:
    """Liquida la deuda completa desde Finanzas. Antes de cerrar la temporada en que se pidió, sin recargo."""
    try:
        if not tiene_deuda(estado):
            return False, "No tienes ninguna deuda de rescate pendiente."
        reg = _datos_club(estado, crear=False)
        mi = estado.get('mi_equipo')
        if reg is None or mi is None:
            return False, "No hay club activo."
        costo, sin_recargo = costo_liquidacion(estado)
        saldo = int(mi.balance)
        if saldo < costo:
            return False, f"No alcanza la caja: necesitas {_dinero(costo)} y tienes {_dinero(saldo)}."
        if costo > 0:
            mi.balance = saldo - costo
            from alpha_football import finanzas as F
            F.anotar_movimiento(estado, "Pago total del préstamo del presidente", -costo, 'rescate')
        extra = " sin recargo" if sin_recargo else ""
        _finalizar_deuda(estado, reg, f"pago total de {_dinero(costo)}{extra}")
        return True, f"Deuda liquidada por {_dinero(costo)}{extra}."
    except Exception as error:
        logger.error(f"rescate: error al pagar todo: {error}", exc_info=True)
        return False, f"No se pudo liquidar la deuda: {error}"


# ════════════════════════════════════════════════════════════ respuestas al correo con decisión

def responder(estado: dict, msg: dict, indice: int, rng: Optional[random.Random] = None) -> list:
    """Resuelve el mensaje con decisión del presidente (Asumir / Plan / Culpar). Devuelve lista de resumen."""
    try:
        evd = msg.get('evento') if isinstance(msg, dict) else None
        if not evd or evd.get('resuelto') is not None:
            return []
        azar = rng or random.Random()
        reg = _datos_club(estado, crear=True)
        indice = max(0, min(int(indice), len(OPCIONES_RESPUESTA) - 1))
        mi = estado.get('mi_equipo')
        club = getattr(mi, 'nombre', 'el club')

        if indice == 0:
            # ASUMIR LA CULPA: confianza -3 en vez de -8
            _ajustar_confianza(estado, CONF_ASUMIR)
            resumen = [f"Asumiste la culpa. El presidente valoró la franqueza (confianza {CONF_ASUMIR})."]
        elif indice == 1:
            # PROMETER UN PLAN: confianza -5, 30 cuotas en vez de 20; si vuelve al rojo antes de pagar, -15
            _ajustar_confianza(estado, CONF_PLAN)
            if reg is not None and int(reg.get('deuda', 0) or 0) > 0:
                reg['cuotas_restantes'] = max(CUOTAS_PLAN, int(reg.get('cuotas_restantes', 0) or 0) + 10)
                reg['plan_prometido'] = True
                reg['plan_incumplido'] = False
            resumen = [f"Prometiste un plan: pasa a {CUOTAS_PLAN} cuotas (confianza {CONF_PLAN}). Si vuelves al rojo antes de pagar, confianza {CONF_PLAN_ROTO}."]
        else:
            # CULPAR A OTRO: 50/50 -> confianza 0 y se ríe, o -14 y sale en la prensa
            if azar.random() < 0.5:
                resumen = ["El presidente soltó una carcajada y dejó pasar el tema (confianza 0)."]
            else:
                _ajustar_confianza(estado, CONF_CULPAR_MAL)
                _publicar_noticia(
                    estado,
                    f"Choque en {club}: el técnico culpa a otros por el rescate",
                    f"En {club} se filtró la discusión tras el rescate financiero. El técnico señaló a terceros y la presidencia enfrió su respaldo.",
                    importancia=4,
                )
                resumen = [f"Salió en la prensa y el presidente se enfureció (confianza {CONF_CULPAR_MAL})."]

        evd['resuelto'] = indice
        evd['resumen'] = resumen
        return resumen
    except Exception as error:
        logger.error(f"rescate: error al responder mensaje del presidente: {error}", exc_info=True)
        return []


def expirar_respuesta(estado: dict, msg: dict, forzar: bool = False) -> bool:
    """Cuenta jornadas sin respuesta al mensaje de rescate. A la 3.ª (o forzado), aplica confianza -8."""
    try:
        evd = msg.get('evento') if isinstance(msg, dict) else None
        if not evd or evd.get('id') != EVENTO_ID or evd.get('resuelto') is not None:
            return False
        if not forzar:
            espera = int(evd.get('jornadas_espera', 0) or 0) + 1
            evd['jornadas_espera'] = espera
            if espera < JORNADAS_LIMITE_RESPUESTA:
                return False
        _ajustar_confianza(estado, CONF_SIN_RESPUESTA)
        evd['resuelto'] = -1
        evd['resumen'] = [f"No respondiste a tiempo: el silencio molestó al presidente (confianza {CONF_SIN_RESPUESTA})."]
        return True
    except Exception as error:
        logger.error(f"rescate: error al expirar respuesta pendiente: {error}")
        return False


def _revisar_respuestas_pendientes(estado: dict) -> None:
    from alpha_football import correo as C
    for m in list(C.bandeja(estado)):
        evd = m.get('evento') or {}
        if evd.get('id') == EVENTO_ID and evd.get('resuelto') is None:
            expirar_respuesta(estado, m, forzar=False)


# ════════════════════════════════════════════════════════════ ejecución por jornada y cierre

def _cobrar_cuota(estado: dict, reg: dict, rng: Optional[random.Random] = None) -> int:
    """Cobra una cuota de liga si no deja la caja en rojo. Si dejaría saldo < 0, se corre a la siguiente."""
    deuda = int(reg.get('deuda', 0) or 0)
    if deuda <= 0:
        return 0
    mi = estado.get('mi_equipo')
    if mi is None:
        return 0
    cuota = cuota_actual(estado)
    if int(mi.balance) - cuota < 0:
        # La cuota nunca puede disparar un nuevo rojo/rescate: se corre a la siguiente jornada
        _comentario_vestuario_atraso(estado, reg, rng)
        return 0
    mi.balance = int(mi.balance) - cuota
    reg['deuda'] = max(0, deuda - cuota)
    reg['cuotas_restantes'] = max(0, int(reg.get('cuotas_restantes', 1) or 1) - 1)
    reg['atraso_avisado'] = False
    from alpha_football import finanzas as F
    F.anotar_movimiento(estado, f"Cuota préstamo del presidente (quedan {reg['cuotas_restantes']})", -cuota, 'rescate')
    if reg['deuda'] <= 0:
        _finalizar_deuda(estado, reg, "última cuota pagada")
    return cuota


def _conceder_rescate(estado: dict, reg: dict, rng: Optional[random.Random] = None) -> str:
    """Otorga el rescate del presidente: calcula préstamo redondeado a 0.1 M, registra deuda, envía correo con decisión y noticia."""
    from alpha_football import correo as C, finanzas as F
    mi, liga = estado['mi_equipo'], estado['liga']
    temporada = _temporada(estado)
    n_jornadas = max(1, int(getattr(liga, 'num_jornadas', 10) or 10))
    sueldo_j = F.masa_salarial(mi, estado) // n_jornadas
    necesario = max(0, -int(mi.balance)) + JORNADAS_SUELDO_PRESTAMO * sueldo_j
    capital = max(REDONDEO_PRESTAMO, ((necesario + REDONDEO_PRESTAMO - 1) // REDONDEO_PRESTAMO) * REDONDEO_PRESTAMO)

    recientes = _rescates_recientes(reg, temporada)
    numero = len(recientes) + 1
    tasa = _tasa_recargo(estado, numero)
    recargo = int(round(capital * tasa))
    deuda_nueva = capital + recargo

    # Diagnosticar causa ANTES de sumar el dinero a la caja
    causa, datos = _diagnosticar_causa(estado, reg, capital, numero)
    datos['monto'] = _dinero(capital)

    mi.balance = int(mi.balance) + capital
    F.anotar_movimiento(estado, "Préstamo del presidente", capital, 'rescate')

    reg['deuda'] = int(reg.get('deuda', 0) or 0) + deuda_nueva
    reg['recargo_perdonable'] = int(reg.get('recargo_perdonable', 0) or 0) + recargo
    reg['cuotas_restantes'] = CUOTAS_INICIALES
    reg['temporada_pedido'] = temporada
    reg['bolsa_ventas'] = 0
    reg['plan_prometido'] = False
    reg['plan_incumplido'] = False
    reg['atraso_avisado'] = False
    reg.setdefault('historial', []).append(temporada)
    if numero >= 2:
        reg['bloqueo_sueldo'] = True

    cuota = cuota_actual(estado)
    j_actual = _jornada(estado)
    j_fin = j_actual + reg['cuotas_restantes']
    if j_fin <= n_jornadas:
        hasta_txt = f"jornada {j_fin} de esta temporada"
    else:
        temp_fin = temporada + (j_fin - 1) // n_jornadas
        j_en_t = ((j_fin - 1) % n_jornadas) + 1
        hasta_txt = f"jornada {j_en_t} de la temporada {temp_fin}"

    rec_txt = f"con recargo del {int(round(tasa * 100))} %" if recargo > 0 else "sin recargo"
    restricciones = ("Mientras debas: solo puedes fichar con lo que entre por ventas (la mitad va a esta deuda) "
                     "y no puedes empezar obras nuevas.")
    if reg.get('bloqueo_sueldo'):
        restricciones += " Tampoco puedes subir sueldos al renovar."
    nota_pronto = (" Si pagas todo en Finanzas antes de cerrar esta temporada, no cobro el recargo."
                   if recargo > 0 else "")

    regano = _elegir_texto(reg, f"causa_{causa}", REGAIN_CAUSA[causa], rng).format(**datos)
    cierre = (f"\n\nPréstamo pedido: {_dinero(capital)} ({rec_txt}, deuda total {_dinero(reg['deuda'])}). "
              f"Cuota: {_dinero(cuota)} por jornada durante {reg['cuotas_restantes']} fechas (hasta la {hasta_txt}). "
              f"{restricciones}{nota_pronto}")

    asunto = "Segundo rescate del presidente" if numero >= 2 else "Rescate del presidente"
    msg = C.enviar(
        estado, 'presidente', asunto, regano + cierre,
        C.accion('finanzas_screen', "VER FINANZAS"),
    )
    msg['evento'] = {
        'id': EVENTO_ID,
        'protagonistas': [],
        'nombres': [],
        'opciones': list(OPCIONES_RESPUESTA),
        'resuelto': None,
        'resumen': [],
        'jornadas_espera': 0,
    }

    _publicar_noticia(
        estado,
        f"Rescate financiero en {mi.nombre}",
        f"La presidencia de {mi.nombre} inyectó {_dinero(capital)} tras cuatro jornadas en rojo. "
        f"El club devolverá {_dinero(reg['deuda'])} en {reg['cuotas_restantes']} cuotas con restricciones en fichajes y obras.",
        importancia=4,
    )
    aviso = f"Rescate del presidente: +{_dinero(capital)} (deuda {_dinero(reg['deuda'])} en {reg['cuotas_restantes']} cuotas)"
    estado['aviso_finanzas'] = aviso
    logger.info(f"Rescate del presidente en {mi.nombre}: capital={capital}, deuda={reg['deuda']}, causa={causa}")
    return aviso


def _activar_ultimatum(estado: dict, reg: dict, rng: Optional[random.Random] = None) -> str:
    """Tercer rescate (o segundo en estricta): sin plata, ultimátum de 5 jornadas o despido."""
    from alpha_football import correo as C
    mi = estado['mi_equipo']
    reg['ultimatum'] = {
        'activo': True,
        'restantes': JORNADAS_ULTIMATUM,
        'inicio_t': _temporada(estado),
        'inicio_j': _jornada(estado),
    }
    texto = _elegir_texto(reg, 'ultimatum', TEXTOS_ULTIMATUM, rng).format(n=JORNADAS_ULTIMATUM)
    C.enviar(
        estado, 'presidente',
        "Ultimátum financiero: no hay más plata",
        f"{texto}\n\nSaldo actual: {_dinero(int(mi.balance))}. Si al pasar {JORNADAS_ULTIMATUM} jornadas sigues en rojo, serás despedido.",
        C.accion('finanzas_screen', "VER FINANZAS"),
    )
    _publicar_noticia(
        estado,
        f"Ultimátum financiero en {mi.nombre}",
        f"La presidencia de {mi.nombre} anunció que no habrá más rescates. El técnico tiene {JORNADAS_ULTIMATUM} jornadas para sacar al club de números rojos o dejará el cargo.",
        importancia=5,
    )
    aviso = f"Ultimátum financiero: {JORNADAS_ULTIMATUM} jornadas para salir del rojo o despido"
    estado['aviso_finanzas'] = aviso
    return aviso


def procesar_jornada(estado: dict, rng: Optional[random.Random] = None) -> dict:
    """Control por jornada de liga del usuario: cuotas, respuestas vencidas, avisos, rescate y ultimátum."""
    resultado = {'cuota': 0, 'rescate': False, 'ultimatum': False}
    try:
        if not activo(estado):
            return resultado
        from alpha_football import correo as C, directiva as D
        mi = estado['mi_equipo']
        dc = estado.setdefault('datos_carrera', {})
        reg = _datos_club(estado, crear=True)
        reg['jornadas_club'] = int(reg.get('jornadas_club', 0) or 0) + 1

        # 1. Revisar mensajes de rescate que esperan respuesta (límite 3 jornadas)
        _revisar_respuestas_pendientes(estado)

        # 2. Cobrar cuota si hay deuda viva (nunca deja la caja en rojo)
        if int(reg.get('deuda', 0) or 0) > 0:
            resultado['cuota'] = _cobrar_cuota(estado, reg, rng)

        # 3. Verificar promesa de plan: si vuelve al rojo antes de pagar, confianza -15
        if (int(mi.balance) < 0 and int(reg.get('deuda', 0) or 0) > 0
                and reg.get('plan_prometido') and not reg.get('plan_incumplido')):
            reg['plan_incumplido'] = True
            _ajustar_confianza(estado, CONF_PLAN_ROTO)
            C.enviar(
                estado, 'presidente',
                "Promesa rota en la caja",
                f"Me prometiste un plan para salir adelante y volviste a caer en rojo ({_dinero(int(mi.balance))}) antes de pagarme. Eso te cuesta 15 puntos de confianza.",
                C.accion('finanzas_screen', "VER FINANZAS"),
            )

        # 4. Si ya había ultimátum financiero activo
        ult = ultimatum_activo(estado)
        if ult is not None:
            if int(mi.balance) >= 0:
                reg['ultimatum'] = None
                dc['jornadas_en_rojo'] = 0
                C.enviar(
                    estado, 'presidente',
                    "Ultimátum financiero cancelado",
                    f"Saliste de números rojos ({_dinero(int(mi.balance))}). Se cancela el ultimátum, pero no vuelvas a tentarle la suerte a la caja.",
                    C.accion('finanzas_screen', "VER FINANZAS"),
                )
            else:
                ult['restantes'] = int(ult.get('restantes', 1) or 1) - 1
                dc['jornadas_en_rojo'] = int(dc.get('jornadas_en_rojo', 0) or 0) + 1
                if ult['restantes'] <= 0:
                    reg['ultimatum'] = None
                    D.marcar_despido(
                        estado,
                        f"Ultimátum financiero incumplido: el club siguió en rojo ({_dinero(int(mi.balance))}) sin crédito para otro rescate.",
                    )
                    estado['aviso_finanzas'] = "Despido: no saliste del rojo en el plazo del ultimátum."
                else:
                    n = ult['restantes']
                    estado['aviso_finanzas'] = f"Ultimátum financiero: te queda{'n' if n != 1 else ''} {n} jornada{'s' if n != 1 else ''} para salir del rojo"
            return resultado

        # 5. Control normal de jornadas seguidas en rojo (compatible con partidas viejas)
        ir = C.accion('finanzas_screen', "VER FINANZAS")
        if int(mi.balance) < 0:
            dc['jornadas_en_rojo'] = n_rojo = int(dc.get('jornadas_en_rojo', 0) or 0) + 1
            if n_rojo >= JORNADAS_RESCATE:
                dc['jornadas_en_rojo'] = 0
                recientes = _rescates_recientes(reg, _temporada(estado))
                if len(recientes) < _max_rescates(estado):
                    _conceder_rescate(estado, reg, rng)
                    resultado['rescate'] = True
                else:
                    _activar_ultimatum(estado, reg, rng)
                    resultado['ultimatum'] = True
            else:
                faltan = JORNADAS_RESCATE - n_rojo
                es_ult = len(_rescates_recientes(reg, _temporada(estado))) >= _max_rescates(estado)
                que_pasa = "habrá ultimátum de despido" if es_ult else "entra el rescate del presidente"
                estado['aviso_finanzas'] = (
                    f"Saldo negativo: en {faltan} jornada{'s' if faltan != 1 else ''} {que_pasa}"
                )
                cuerpo = _elegir_texto(reg, f"aviso_{n_rojo}", AVISOS_ROJO[n_rojo], rng).format(
                    saldo=_dinero(int(mi.balance)),
                    faltan=faltan,
                )
                asunto = "Caja en rojo" if n_rojo == 1 else f"Siguen los números rojos ({n_rojo}/{JORNADAS_RESCATE})"
                C.enviar(estado, 'presidente', asunto, cuerpo, ir)
        else:
            if int(dc.get('jornadas_en_rojo', 0) or 0) > 0:
                C.enviar(
                    estado, 'presidente', "Caja de vuelta en positivo",
                    f"Por fin veo números sin signo menos ({_dinero(int(mi.balance))}). Queda cancelada la alerta de rescate.",
                    ir,
                )
            dc['jornadas_en_rojo'] = 0
        return resultado
    except Exception as error:
        logger.error(f"rescate: error en procesar_jornada: {error}", exc_info=True)
        return resultado


def al_cerrar_temporada(estado: dict) -> None:
    """La deuda pasa de temporada intacta; solo caduca el beneficio de pagar sin recargo de la temporada cerrada."""
    try:
        if not activo(estado):
            return
        reg = _datos_club(estado, crear=False)
        if not reg:
            return
        # Al cerrar la temporada caduca el perdón del recargo para deudas ya pedidas
        reg['recargo_perdonable'] = 0
    except Exception as error:
        logger.error(f"rescate: error en al_cerrar_temporada: {error}")


def al_cambiar_club(estado: dict) -> None:
    """Al cambiar de club la deuda se queda con el club anterior; en el nuevo arranca contador de jornadas."""
    try:
        if not activo(estado):
            return
        reg = _datos_club(estado, crear=True)
        if reg is not None:
            reg['jornadas_club'] = 0
    except Exception as error:
        logger.error(f"rescate: error en al_cambiar_club: {error}")


# ════════════════════════════════════════════════════════════ rueda de prensa

def preguntas_prensa(estado: dict) -> list:
    """Devuelve preguntas de rueda de prensa sobre la deuda del rescate si el club debe plata."""
    try:
        if not tiene_deuda(estado):
            return []
        reg = _datos_club(estado, crear=False) or {}
        deuda_txt = _dinero(int(reg.get('deuda', 0) or 0))
        club = _club_nombre(estado) or "el club"
        out = []
        for q in PREGUNTAS_PRENSA_DEUDA:
            out.append({
                'texto': q['texto'].format(deuda=deuda_txt, club=club),
                'respuestas': {k: v.format(deuda=deuda_txt, club=club) for k, v in q['respuestas'].items()},
            })
        return out
    except Exception as error:
        logger.error(f"rescate: error armando preguntas de prensa: {error}")
        return []
