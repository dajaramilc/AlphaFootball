# -*- coding: utf-8 -*-
"""
Alpha Football v0.4 — MODELOS Y CONTRATO DE DATOS.

Este módulo define las estructuras de datos (dataclasses) del juego: Jugador, Equipo,
Liga, Resultado, Standing y el EstadoJuego raíz.
Incluye lógica de serialización y deserialización tolerante a fallos para dar soporte
a versiones anteriores del guardado.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Optional

from alpha_football import energia as _E, forma as _FO
from alpha_football import posiciones as _P
from alpha_football import edicion as _ED

# Configuración del logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Versión del esquema de datos
SCHEMA_VERSION = 5


def _verdadero(v) -> bool:
    return v is True or (isinstance(v, int) and not isinstance(v, bool) and v == 1)


def _entero_lim(v, lo: int, hi: int, defecto: int = 0) -> int:
    try:
        if isinstance(v, bool):
            return defecto
        n = int(v)
    except (TypeError, ValueError, OverflowError):
        return defecto
    return max(lo, min(hi, n))


def _float_lim(v, lo: float, hi: float, defecto: float = 0.0) -> float:
    try:
        if isinstance(v, bool):
            return defecto
        n = float(v)
    except (TypeError, ValueError, OverflowError):
        return defecto
    if n != n:
        return defecto
    return max(lo, min(hi, n))


# Enums de navegación y UI
class Pantalla(str, Enum):
    MENU = "menu"
    SELECCION_LIGA = "seleccion_liga"
    SELECCION_EQUIPO = "seleccion_equipo"
    TEMPORADA = "temporada"
    PARTIDO = "partido"
    MERCADO = "mercado"
    COPA = "copa"
    CAREER = "career"  # Historial de carrera

# El techo que tuvo de verdad: bases editadas y partidas viejas lo traían pegado a su media (85 u 86)
_TECHOS = {("Neymar", "Duro-en-fiesta"): 92}


def techo_real(nombre: str, apellido: str, potencial: int) -> int:
    return _TECHOS.get((nombre, apellido), potencial) if potencial in (85, 86) else potencial


@dataclass
class Jugador:
    """
    Representa un futbolista de parodia con sus 5 atributos principales
    y sus rasgos/moral correspondientes.
    """
    nombre: str
    apellido: str
    posicion: str  # POR, DEF, MED, DEL
    ataque: int
    defensa: int
    fisico: int
    tecnica: int
    mental: int
    moral: int = 70
    rasgo: Optional[str] = None
    lesion_dias: int = 0
    id: int = 0                  # Identificador para mercado/guardado
    partidos_sancion: int = 0
    goles: int = 0
    goles_liga: int = 0                # v0.5.0: goles en la liga actual (el total vive en `goles`)
    # --- Fase 3: desarrollo dinámico y valor de mercado ---
    asistencias: int = 0
    partidos_jugados: int = 0
    promedio_nota: float = 0.0
    progreso_desarrollo: float = 0.0   # acumulador oculto; al llegar a 1.0 sube OVR
    valor: int = 0                     # valor de mercado recalculado tras cada partido
    edad: int = 25
    # v0.8.x: techo de OVR del jugador ("potencial final"). Si 0 = "aún sin calcular"
    # (se deriva perezosamente con `desarrollo.calcular_potencial` cuando hace falta).
    # El desarrollo por partido y el pasivo por temporada NUNCA dejan que el OVR lo supere.
    potencial: int = 0
    # --- v0.7: atributo de penales y estadística de vallas invictas ---
    penales: int = 0                   # habilidad para cobrar penales (0 = derivar de tecnica/mental)
    porterias_cero: int = 0            # vallas invictas (clean sheets) para la tabla de porteros
    # v2.3.8: nacionalidad (se deriva del país de su liga si falta; la heredan los regens)
    nacionalidad: str = ""
    # v2.6.0: marcado como transferible por el user (atrae ofertas de la IA).
    transferible: bool = False
    # v2.9.0: contrato (salario anual, años que le quedan, cláusula de rescisión).
    # salario 0 = "sin contrato asignado" (se completa con finanzas.asegurar_contrato).
    salario: int = 0
    contrato_anios: int = 0
    clausula: int = 0
    # v3.1.0: vestuario y físico. resistencia/personalidad vacíos = derivar (saves viejos).
    resistencia: int = 0
    energia: float = 100.0
    dorsal: int = 0                    # 0 = sin asignar (identidad.dorsales)
    dorsal_club: str = ""              # club que le dio el dorsal: al cambiar de club es "nuevo"
    personalidad: str = ""
    cara: str = ""                     # llave de su ficha de aspecto si le cambiaron el nombre (aspecto.ficha)
    pide_salir: bool = False
    jornadas_moral_baja: int = 0
    notas_recientes: list = field(default_factory=list)
    # v4.4.0: salidas de jugadores (salidas.py) y causas de la moral (vestuario.actualizar_moral)
    salida_forzada: bool = False
    escalon_salida: int = 0
    causas_moral: list = field(default_factory=list)
    jornadas_sin_jugar: int = 0
    cinta: int = 0                     # partidos de capitán en toda la carrera; una copa levantada cuenta más (capitan.py)
    descontento_avisado: bool = False
    renovacion_avisada: bool = False       # v0.4.10.0: ya escribió pidiendo renovar este contrato
    # sanciones por competición y amarillas acumuladas de la temporada (sanciones.py);
    # partidos_sancion queda como la sanción de LIGA
    sancion_copa: int = 0
    amarillas_liga: int = 0
    amarillas_copa: int = 0
    # préstamo en curso (solo mientras está cedido): dueño, club donde juega, % del sueldo que
    # paga el dueño, [temporada, jornada] de regreso y duración en meses (prestamos.py)
    prestamo: Optional[dict] = None
    # ventana en la que cambió de club ('<temporada>-verano'|'<temporada>-invierno'): en esa misma
    # ventana no puede volver a ser traspasado (solo cedido a préstamo)
    ventana_traspaso: str = ""
    remate: bool = False                        # v4.6.0: rematado por un club en quiebra (precio 60%)
    rebaja_pct: int = 0                         # rebaja (%) por club en apuros financieros (15..30)
    rebaja_motivo: str = ""                     # motivo de la rebaja del club en apuros
    joya: bool = False                          # v4.8.0: joya de cantera (solo mientras está en la cantera)
    llegada: int = 0                            # temporada en que llegó a tu club (0 = ya estaba)
    legado: float = 0.0                         # su lugar en la historia, 0-100 (estatus.py); 0 = sin calcular
    legado_fijo: bool = False                   # el editor puso su lugar en la historia
    carino_extra: int = 0                       # el editor: cuánto más o menos lo quiere su hinchada
    carino_de: str = ""                         # el club de ese cariño
    lider_fijo: int = -1                        # el editor puso su nivel de líder (0 a 5, capitan.py); -1 = el suyo
    canterano: str = ""                         # v0.4.11.0: club que lo formó (subido desde su cantera); '' = no
    # v0.4.26.0: forma (forma.py). `forma` = nivel guardado ('' = se deriva de notas_recientes), `imparable_partidos` =
    # partidos que lleva en racha imparable, `racha_notas_altas` = notas seguidas >= 7.7 fuera de la racha y
    # `forma_datos` = {'media0', 'pot0'} al activarse la racha, 'pot_temp' (potencial ganado esta temporada), 'piso'.
    forma: str = ""
    imparable_partidos: int = 0
    racha_notas_altas: int = 0
    forma_datos: dict = field(default_factory=dict)
    puesto: str = ""                           # puesto de los 15 ('' = derivar, ver posiciones.py)
    puestos_sec: list = field(default_factory=list)   # secundarios (máx. 4)
    aspecto: dict = field(default_factory=dict)       # cara puesta en el editor (vacío = la de siempre)
    energia_vivo: Optional[float] = None       # transitorio: energía en el tramo que se simula

    def __post_init__(self):
        # Si no se especificó el atributo de penales, derivarlo de técnica/mental (cubre
        # TODOS los sitios de creación: data/*, plantilla, free_agents, internacional...).
        try:
            if not self.penales:
                self.penales = (int(self.tecnica) + int(self.mental)) // 2
        except Exception:
            self.penales = 60
        # v3.1.0: resistencia y personalidad deterministas por jugador (cubre saves viejos).
        try:
            semilla = f"{self.id}|{self.nombre}|{self.apellido}"
            if not self.resistencia:
                self.resistencia = _E.resistencia_inicial(self.fisico, self.edad, self.rasgo, semilla)
            if not self.personalidad:
                from alpha_football.vestuario import personalidad_inicial
                self.personalidad = personalidad_inicial(self.rasgo, semilla)
            if self.personalidad == 'lider':      # el sorteo no hace líder al que ya se revisó y no lo es
                from alpha_football.capitan import natural
                self.personalidad = 'normal' if natural(self) == 0 else 'lider'
        except Exception:
            self.resistencia = self.resistencia or 50
            self.personalidad = self.personalidad or 'normal'

    @property
    def overall(self) -> int:
        """Promedio simple de los 5 atributos de habilidad."""
        try:
            return (self.ataque + self.defensa + self.fisico + self.tecnica + self.mental) // 5
        except Exception as e:
            logger.error(f"Error al calcular overall: {e}. Retornando 50 por defecto.")
            return 50

    @property
    def nombre_completo(self) -> str:
        """Nombre y apellido juntos."""
        return f"{self.nombre} {self.apellido}".strip()

    @property
    def nombre_corto(self) -> str:
        """Inicial y apellido; solo el apellido si tiene un único nombre."""
        return f"{self.nombre[:1]}. {self.apellido}" if self.nombre else self.apellido

    @property
    def disponible(self) -> bool:
        """Indica si el jugador puede ser alineado en el partido."""
        from alpha_football.sanciones import sancionado   # la sanción de la competición que se juega
        return self.lesion_dias == 0 and not sancionado(self)

    def poder_ataque_efectivo(self, mult: float = 1.0) -> float:
        """Calcula la efectividad ofensiva modificada por moral y rasgos."""
        try:
            base = ((self.ataque + self.tecnica * 0.5 + self.fisico * 0.3)
                    * _E.factor_moral(self.moral) * _E.factor_energia(_E.energia_actual(self)) * _E.factor_piernas(self)
                    * _FO.factor_juego(self))
            if self.rasgo == "regateador":
                base *= 1.15
            elif self.rasgo == "pulmon_de_hierro":
                base *= 1.05
            return max(1.0, base * mult)
        except Exception as e:
            logger.error(f"Error al calcular poder de ataque efectivo: {e}")
            return float(self.ataque)

    def poder_defensa_efectivo(self, mult: float = 1.0) -> float:
        """Calcula la efectividad defensiva modificada por moral y rasgos."""
        try:
            base = ((self.defensa + self.fisico * 0.5 + self.mental * 0.3)
                    * _E.factor_moral(self.moral) * _E.factor_energia(_E.energia_actual(self)) * _E.factor_piernas(self)
                    * _FO.factor_juego(self))
            if self.rasgo == "rustico":
                base *= 1.20
            elif self.rasgo == "lider":
                base *= 1.08
            return max(1.0, base * mult)
        except Exception as e:
            logger.error(f"Error al calcular poder de defensa efectivo: {e}")
            return float(self.defensa)

    def to_dict(self) -> dict[str, Any]:
        """Serializa a diccionario plano para JSON."""
        # v0.8.1: 'overall' es @property (calculado de los 5 atributos), así que
        # asdict() no lo incluye. Lo añadimos explícitamente para que el editor
        # y otros consumidores lo lean bien sin tener que recalcular.
        d = asdict(self)
        d.pop("energia_vivo", None)
        try:
            d["overall"] = self.overall
        except Exception:
            d["overall"] = 50
        return d

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "Jugador":
        """Deserializa de forma tolerante a fallos y compatible con versiones viejas."""
        try:
            nombre = str(datos.get("nombre", "Jugador"))
            
            # Soporte si no había apellido separado
            if "apellido" in datos:
                apellido = str(datos["apellido"])
            else:
                partes = nombre.split(" ", 1)
                nombre = partes[0]
                apellido = partes[1] if len(partes) > 1 else "Parodia"

            posicion = str(datos.get("posicion", "MED"))
            
            # Carga compatible de atributos de habilidades o general
            if "ataque" in datos:
                ataque = int(datos["ataque"])
                defensa = int(datos["defensa"])
                fisico = int(datos["fisico"])
                tecnica = int(datos["tecnica"])
                mental = int(datos["mental"])
            else:
                nivel = int(datos.get("nivel", datos.get("overall", 60)))
                ataque = defensa = fisico = tecnica = mental = nivel

            moral = int(datos.get("moral", 70))
            rasgo = datos.get("rasgo")
            
            # Manejo de lesiones y sanciones
            lesion_dias = int(datos.get("lesion_dias", 0))
            if lesion_dias == 0 and int(datos.get("lesion_partidos", 0) or 0) > 0:
                lesion_dias = int(datos["lesion_partidos"]) * 7      # v0.4.19.0: saves viejos (partidos) -> días
            if lesion_dias == 0 and datos.get("lesionado", False):
                lesion_dias = 21
                
            partidos_sancion = int(datos.get("partidos_sancion", 0))
            goles = int(datos.get("goles", 0))
            goles_liga = datos.get("goles_liga")
            goles_liga = goles if goles_liga is None else int(goles_liga or 0)
            # Fase 3: campos de desarrollo y valor (tolerantes con saves viejos)
            asistencias = int(datos.get("asistencias", 0))
            partidos_jugados = int(datos.get("partidos_jugados", 0))
            promedio_nota = float(datos.get("promedio_nota", 0.0))
            progreso_desarrollo = float(datos.get("progreso_desarrollo", 0.0))
            valor = int(datos.get("valor", 0))
            edad = int(datos.get("edad", 25))
            # v0.8.x: potencial (techo de OVR). 0 = "sin calcular" → se derivará perezoso
            # en `asignar_valores_iniciales` o al aplicar el primer desarrollo. Tolerante:
            # saves viejos sin la clave cargan con 0 sin romper.
            potencial = techo_real(str(datos.get("nombre", "")), str(datos.get("apellido", "")), int(datos.get("potencial", 0)))
            # v0.7: penales (si falta, se deriva de técnica/mental) y vallas invictas.
            penales = int(datos.get("penales", 0)) or ((tecnica + mental) // 2)
            porterias_cero = int(datos.get("porterias_cero", 0))
            import random
            id_jug = int(datos.get("id", random.randint(1000, 9999) if "id" not in datos else datos["id"]))

            return cls(
                nombre=nombre,
                apellido=apellido,
                posicion=posicion,
                puesto=str(datos.get("puesto", "") or ""),
                dorsal=int(datos.get("dorsal", 0) or 0),
                dorsal_club=str(datos.get("dorsal_club", "") or ""),
                puestos_sec=[str(p) for p in (datos.get("puestos_sec") or [])][:4],
                aspecto=datos["aspecto"] if isinstance(datos.get("aspecto"), dict) else {},
                ataque=ataque,
                defensa=defensa,
                fisico=fisico,
                tecnica=tecnica,
                mental=mental,
                moral=moral,
                rasgo=rasgo,
                lesion_dias=lesion_dias,
                id=id_jug,
                partidos_sancion=partidos_sancion,
                goles=goles,
                goles_liga=goles_liga,
                asistencias=asistencias,
                partidos_jugados=partidos_jugados,
                promedio_nota=promedio_nota,
                progreso_desarrollo=progreso_desarrollo,
                valor=valor,
                edad=edad,
                penales=penales,
                porterias_cero=porterias_cero,
                potencial=potencial,
                nacionalidad=str(datos.get("nacionalidad", "") or ""),
                transferible=bool(datos.get("transferible", False)),
                salario=int(datos.get("salario", 0) or 0),
                contrato_anios=int(datos.get("contrato_anios", 0) or 0),
                clausula=int(datos.get("clausula", 0) or 0),
                resistencia=int(datos.get("resistencia", 0) or 0),
                energia=float(datos["energia"]) if datos.get("energia") is not None else 100.0,
                personalidad=str(datos.get("personalidad", "") or ""),
                cara=str(datos.get("cara", "") or ""),
                pide_salir=bool(datos.get("pide_salir", False)),
                jornadas_moral_baja=int(datos.get("jornadas_moral_baja", 0) or 0),
                notas_recientes=[float(x) for x in (datos.get("notas_recientes") or [])][-5:],
                salida_forzada=bool(datos.get("salida_forzada", False)),          # v4.4.0
                escalon_salida=int(datos.get("escalon_salida", 0) or 0),
                causas_moral=[dict(c) for c in (datos.get("causas_moral") or []) if isinstance(c, dict)][-4:],
                jornadas_sin_jugar=int(datos.get("jornadas_sin_jugar", 0) or 0),
                cinta=max(0, int(datos.get("cinta", 0) or 0)),
                descontento_avisado=bool(datos.get("descontento_avisado", False)),
                renovacion_avisada=bool(datos.get("renovacion_avisada", False)),      # v0.4.10.0
                sancion_copa=int(datos.get("sancion_copa", 0) or 0),
                amarillas_liga=int(datos.get("amarillas_liga", 0) or 0),
                amarillas_copa=int(datos.get("amarillas_copa", 0) or 0),
                prestamo=dict(datos["prestamo"]) if isinstance(datos.get("prestamo"), dict) else None,
                ventana_traspaso=str(datos.get("ventana_traspaso", "") or ""),
                remate=bool(datos.get("remate", False)),
                rebaja_pct=max(0, min(50, int(datos.get("rebaja_pct", 0) or 0))),
                rebaja_motivo=str(datos.get("rebaja_motivo", "") or ""),
                joya=bool(datos.get("joya", False)),
                llegada=int(datos.get("llegada", 0) or 0),
                legado=_float_lim(datos.get("legado", 0), 0.0, 100.0, 0.0),
                legado_fijo=_verdadero(datos.get("legado_fijo", False)),
                carino_extra=_entero_lim(datos.get("carino_extra", 0), -40, 40, 0),
                lider_fijo=_entero_lim(datos.get("lider_fijo", -1), -1, 5, -1),
                carino_de=(datos.get("carino_de") if isinstance(datos.get("carino_de"), str) else "") or "",
                canterano=str(datos.get("canterano", "") or ""),                     # v0.4.11.0
                forma=(str(datos.get("forma", "") or "") if str(datos.get("forma", "") or "") in
                       ("pesima", "mala", "normal", "buena", "imparable") else ""),   # v0.4.26.0
                imparable_partidos=int(datos.get("imparable_partidos", 0) or 0),
                racha_notas_altas=int(datos.get("racha_notas_altas", 0) or 0),
                forma_datos=dict(datos["forma_datos"]) if isinstance(datos.get("forma_datos"), dict) else {},
            )
        except Exception as e:
            logger.warning(f"Excepción al reconstruir Jugador: {e}. Usando fallback.")
            return cls("Jugador", "Desconocido", "MED", 60, 60, 60, 60, 60)

def asegurar_ids_unicos(equipo) -> None:
    """v3.1.0: ids 0 o repetidos dentro del equipo (reemplazos, libres, saves viejos) pasan a ser
    únicos: el cierre físico y la moral cuentan minutos por id de jugador."""
    try:
        js = list(getattr(equipo, 'jugadores', []) or [])
        siguiente = max([int(getattr(j, 'id', 0) or 0) for j in js] + [10_000]) + 1
        vistos = set()
        for j in js:
            if not getattr(j, 'id', 0) or j.id in vistos:
                j.id = siguiente
                siguiente += 1
            vistos.add(j.id)
    except Exception as e:
        logger.error(f"No se pudieron normalizar los ids de {getattr(equipo, 'nombre', '?')}: {e}")


_ENLACES = {'de', 'del', 'la', 'las', 'los', 'el', 'y', 'sin', 'con', '-'}
_NOMBRES_DE_MUCHOS = {'atlético', 'atletico', 'club', 'deportivo', 'deportes', 'independiente', 'real', 'racing', 'sporting', 'universidad', 'unión',
                      'union', 'san', 'santa', 'al', 'fc', 'cd', 'los', 'new', 'manchester', 'nacional', 'olympique', 'inter', 'american', 'borussia',
                      'fortaleza', 'tigre', 'central', 'uruguay'}


@dataclass
class Equipo:
    """
    Representa un club de fútbol, su presupuesto, su estilo de juego,
    la lista de jugadores y estadísticas en la liga.
    """
    nombre: str
    ciudad: str
    estrellas: float
    estilo_dt: str
    balance: int
    jugadores: list[Jugador] = field(default_factory=list)
    es_usuario: bool = False
    # v0.7: nombre corto (anti-solapamiento en menús) y familiaridad táctica acumulada.
    nombre_corto: str = ""
    tactica_familiaridad: dict[str, float] = field(default_factory=dict)
    # v2.5.0: mentalidad por defecto del equipo (autobus/defensiva/normal/ofensiva/todo_o_nada).
    mentalidad: str = "normal"
    # balón parado: id del jugador que cobra (0 = el de mejor técnica)
    cobra_libres: int = 0
    cobra_corners: int = 0
    capitan: int = 0                 # id del que lleva la cinta (0 = el de más liderazgo, ver capitan.py)
    # órdenes, papeles, marca y balón parado (ver ordenes.py); vacío = lo que manda el estilo
    ordenes: dict = field(default_factory=dict)
    # v2.3 (Fase 6): división actual del equipo (1 o 2). Se setea en el swap
    # de promoción/relegación. Default 1 (1ª división) para retrocompatibilidad.
    division: int = 1
    rival: str = ""          # v3.1.0: nombre del club clásico
    rivales_extra: list = field(default_factory=list)   # otros clásicos (club creado por el user)
    dt_nombre: str = ""      # v3.4.0: DT puesto a mano en el editor
    dt_estilo: str = ""      # v4.6.0: estilo del DT puesto en el editor ("" = el real / el del club)
    dt_calif: int = 0        # v4.6.0: calificación del DT puesta en el editor (0 = según estrellas)
    dt_nacionalidad: str = ""   # v0.4.22.0: nacionalidad del DT puesta en el editor ("" = una al azar)
    dt_edad: int = 0            # v0.4.22.0: edad del DT puesta en el editor (0 = una al azar)
    dt_sin: bool = False        # v0.4.22.0: el editor dejó al club sin DT (la carrera le genera uno)
    # v4.9.2: patrocinios de la primera temporada puestos en el editor ({espacio: marca}; vacío = los reales)
    patrocinios: dict = field(default_factory=dict)
    # colores y dorsal puestos a mano (vacío = la ficha del club) y nombre antes de editarlo
    identidad: dict = field(default_factory=dict)
    nombre_original: str = ""
    sin_fichajes_hasta: int = 0   # v4.6.0: quebró: no ficha hasta terminar esa temporada
    extras: dict = field(default_factory=dict)   # campos ampliados del editor (edicion.py)
    estrellas_inicio: float = 0.0 # las que tenía al empezar la partida (0 = no ha cambiado de tamaño: crecimiento.py)
    sancion_puntos: int = 0       # v4.6.0: puntos restados por quiebra esta temporada (el recuento los respeta)

    # Estadísticas de liga acumuladas
    puntos: int = 0
    pj: int = 0
    pg: int = 0
    pe: int = 0
    pp: int = 0
    gf: int = 0
    gc: int = 0

    def __post_init__(self):
        # Puestos de quienes no los traen, repartidos dentro de la plantilla
        try:
            _P.asignar_puestos(self.jugadores)
        except Exception as e:
            logger.error(f"No se pudieron asignar los puestos: {e}")

    @property
    def id(self) -> str:
        """Genera un identificador único estable a partir de su nombre."""
        return self.nombre.lower().replace(" ", "_")

    @property
    def corto(self) -> str:
        """Nombre corto para menús; si no se definió, las primeras palabras que quepan en 14 letras."""
        if self.nombre_corto and (len(self.nombre) <= 14 or self.nombre_corto != self.nombre[:14]):   # mocho por letras no cuenta
            return self.nombre_corto
        if len(self.nombre) <= 14:
            return self.nombre
        palabras = self.nombre[:15].split(' ')[:-1]                 # la última quedó mocha
        while palabras and palabras[-1].lower() in _ENLACES:
            palabras.pop()
        if not palabras or (len(palabras) == 1 and palabras[0].lower() in _NOMBRES_DE_MUCHOS):
            todas, palabras = self.nombre.split(' '), []            # «Deportivo» a secas no dice cuál: van dos palabras de verdad
            while todas and sum(p.lower() not in _ENLACES for p in palabras) < 2:
                palabras.append(todas.pop(0))
        return ' '.join(palabras).rstrip('-')

    @property
    def once_disponible(self) -> list[Jugador]:
        """Retorna los jugadores habilitados (sin lesiones)."""
        disponibles = [j for j in self.jugadores if j.disponible]
        return disponibles if disponibles else self.jugadores

    @property
    def ovr_promedio(self) -> int:
        """Promedio overall de los jugadores del club."""
        if not self.jugadores:
            return 0
        return sum(j.overall for j in self.jugadores) // len(self.jugadores)

    @property
    def jugador_estrella(self) -> Jugador:
        """El jugador con mayor overall."""
        if not self.jugadores:
            raise ValueError("El equipo no tiene jugadores.")
        return max(self.jugadores, key=lambda j: j.overall)

    def promedio_ataque(self, mult: float = 1.0) -> float:
        """Promedio de poder ofensivo efectivo de los alineados."""
        disponibles = self.once_disponible
        if not disponibles:
            return 0.0
        return sum(j.poder_ataque_efectivo(mult) for j in disponibles) / len(disponibles)

    def promedio_defensa(self, mult: float = 1.0) -> float:
        """Promedio de poder defensivo efectivo de los alineados."""
        disponibles = self.once_disponible
        if not disponibles:
            return 0.0
        return sum(j.poder_defensa_efectivo(mult) for j in disponibles) / len(disponibles)

    def promedio_tecnica_mental(self) -> float:
        """Promedio de técnica y mentalidad combinadas (usado para posesión)."""
        disponibles = self.once_disponible
        if not disponibles:
            return 0.0
        return sum((j.tecnica + j.mental) / 2.0 for j in disponibles) / len(disponibles)

    def to_dict(self) -> dict[str, Any]:
        """Serializa a diccionario."""
        datos = asdict(self)
        datos["jugadores"] = [j.to_dict() for j in self.jugadores]
        return datos

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "Equipo":
        """Deserializa tolerando campos ausentes."""
        try:
            # v3.3.0: estilos viejos del editor → los 9 actuales (import local: evita ciclos).
            from alpha_football.estilos import normalizar_estilo as _normalizar_estilo
            from alpha_football.ordenes import limpias as _ordenes_limpias
            jugadores_datos = datos.get("jugadores", [])
            jugadores = [Jugador.from_dict(j) for j in jugadores_datos]
            nombre_equipo = str(datos.get("nombre", "Equipo"))
            for jd, j in zip(jugadores_datos, jugadores):
                if not isinstance(jd, dict):
                    continue
                if j.carino_extra and not j.carino_de:
                    j.carino_de = nombre_equipo
                if _verdadero(jd.get("de_casa")) and not j.canterano:
                    j.canterano = nombre_equipo
            
            # Soporte de mapeo balance vs presupuesto (esquema Claude millones vs enteros)
            if "balance" in datos:
                balance = int(datos.get("balance") or 0)
            else:
                _pres = datos.get("presupuesto", 10.0)
                balance = int(float(10.0 if _pres is None else _pres) * 1_000_000)

            return cls(
                nombre=nombre_equipo,
                ciudad=str(datos.get("ciudad", "Ciudad")),
                estrellas=float(datos.get("estrellas", 3.0)),
                estilo_dt=_normalizar_estilo(datos.get("estilo_dt", "cruyffismo")),  # v3.3.0
                balance=balance,
                jugadores=jugadores,
                es_usuario=bool(datos.get("es_usuario", False)),
                nombre_corto=str(datos.get("nombre_corto", "")),
                tactica_familiaridad=dict(datos.get("tactica_familiaridad", {}) or {}),
                mentalidad=(datos.get("mentalidad") if datos.get("mentalidad") in
                            ("autobus", "defensiva", "normal", "ofensiva", "todo_o_nada") else "normal"),
                cobra_libres=_ED.entero(datos.get("cobra_libres", 0)),
                cobra_corners=_ED.entero(datos.get("cobra_corners", 0)),
                capitan=_ED.entero(datos.get("capitan", 0)),
                ordenes=_ordenes_limpias(datos.get("ordenes")),
                puntos=int(datos.get("puntos", 0)),
                pj=int(datos.get("pj", 0)),
                pg=int(datos.get("pg", 0)),
                pe=int(datos.get("pe", 0)),
                pp=int(datos.get("pp", 0)),
                gf=int(datos.get("gf", 0)),
                gc=int(datos.get("gc", 0)),
                # v2.3: division default 1 (retrocompatible con saves viejos)
                division=int(datos.get("division", 1)),
                sin_fichajes_hasta=int(datos.get("sin_fichajes_hasta", 0) or 0),
                sancion_puntos=int(datos.get("sancion_puntos", 0) or 0),
                estrellas_inicio=float(datos.get("estrellas_inicio", 0) or 0),
                rival=str(datos.get("rival", "") or ""),
                rivales_extra=[str(r) for r in datos.get("rivales_extra") or []]
                if isinstance(datos.get("rivales_extra"), (list, type(None))) else [],
                extras=_ED.limpiar(datos.get("extras")),
                dt_nombre=str(datos.get("dt_nombre", "") or ""),  # v3.4.0
                dt_estilo=_normalizar_estilo(datos["dt_estilo"]) if datos.get("dt_estilo") else "",  # v4.6.0
                dt_calif=int(datos.get("dt_calif", 0) or 0),
                dt_nacionalidad=str(datos.get("dt_nacionalidad", "") or ""),   # v0.4.22.0
                dt_edad=int(datos.get("dt_edad", 0) or 0),
                dt_sin=bool(datos.get("dt_sin", False)),
                patrocinios={str(k): str(v) for k, v in (datos.get("patrocinios") or {}).items() if v},  # v4.9.2
                identidad=dict(datos.get("identidad") or {}),
                nombre_original=str(datos.get("nombre_original", "") or ""),
            )
        except Exception as e:
            logger.error(f"Error al reconstruir Equipo: {e}")
            return cls("Equipo Ficticio", "Ciudad", 3.0, "cruyffismo", 5_000_000, [])

@dataclass
class Resultado:
    """Representa el marcador de un partido finalizado."""
    equipo_local: str
    equipo_visitante: str
    goles_local: int
    goles_visitante: int
    penales: Optional[str] = None
    ganador: Optional[str] = None

@dataclass
class Standing:
    """Una entrada en la tabla de clasificaciones de la liga."""
    equipo: Equipo
    pj: int = 0
    g: int = 0
    e: int = 0
    p: int = 0
    gf: int = 0
    gc: int = 0
    pts: int = 0

    @property
    def dg(self) -> int:
        """Diferencia de goles."""
        return self.gf - self.gc

@dataclass
class Partido:
    """Un partido agendado en el fixture de liga o copa."""
    local_id: str
    visitante_id: str
    jornada: int = 0
    goles_local: Optional[int] = None
    goles_visitante: Optional[int] = None
    penales: Optional[str] = None
    jugado: bool = False
    ganador_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "Partido":
        return cls(
            local_id=str(datos["local_id"]),
            visitante_id=str(datos["visitante_id"]),
            jornada=int(datos.get("jornada", 0)),
            goles_local=datos.get("goles_local"),
            goles_visitante=datos.get("goles_visitante"),
            penales=datos.get("penales"),
            jugado=bool(datos.get("jugado", False)),
            ganador_id=datos.get("ganador_id")
        )

@dataclass
class Liga:
    """Representa una liga nacional en el sistema multi-liga."""
    nombre: str
    tipo: str  # betplay, laliga, premier, brasil, argentina
    equipos: list[Equipo]
    num_jornadas: int
    # v2.3 (Fase 3): división de la liga (1 = primera, 2 = segunda).
    # Las ligas existentes quedan en division=1 por default (retrocompatible).
    division: int = 1
    calendario: list[Partido] = field(default_factory=list)
    jornada_actual: int = 1

    def to_dict(self) -> dict[str, Any]:
        datos = asdict(self)
        datos["equipos"] = [e.to_dict() for e in self.equipos]
        datos["calendario"] = [p.to_dict() for p in self.calendario]
        return datos

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "Liga":
        try:
            equipos = [Equipo.from_dict(e) for e in datos.get("equipos", [])]
            calendario = [Partido.from_dict(p) for p in datos.get("calendario", [])]
            return cls(
                nombre=str(datos.get("nombre", "Liga")),
                tipo=str(datos.get("tipo", "betplay")),
                equipos=equipos,
                num_jornadas=int(datos.get("num_jornadas", 14)),
                # v2.3: division default 1 para retrocompatibilidad con saves viejos
                division=int(datos.get("division", 1)),
                calendario=calendario,
                jornada_actual=int(datos.get("jornada_actual", 1))
            )
        except Exception as e:
            logger.error(f"Error al reconstruir Liga: {e}")
            return cls("Liga", "betplay", [], 14)

@dataclass
class Copa:
    """Almacena el estado de un torneo internacional de copa."""
    tipo: str  # libertadores, champions
    nombre: str
    fase: str = "grupos"  # grupos, octavos, cuartos, semifinal, final, terminada
    equipos_ids: list[str] = field(default_factory=list)
    partidos: list[Partido] = field(default_factory=list)
    campeon_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        datos = asdict(self)
        datos["partidos"] = [p.to_dict() for p in self.partidos]
        return datos

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "Copa":
        partidos = [Partido.from_dict(p) for p in datos.get("partidos", [])]
        return cls(
            tipo=str(datos.get("tipo", "libertadores")),
            nombre=str(datos.get("nombre", "Copa")),
            fase=str(datos.get("fase", "grupos")),
            equipos_ids=list(datos.get("equipos_ids", [])),
            partidos=partidos,
            campeon_id=datos.get("campeon_id")
        )

@dataclass
class OfertaMercado:
    """Una oferta de transferencia activa."""
    jugador_id: int
    equipo_origen_id: str
    equipo_destino_id: str
    monto: int
    aceptada: Optional[bool] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "OfertaMercado":
        return cls(
            jugador_id=int(datos["jugador_id"]),
            equipo_origen_id=str(datos["equipo_origen_id"]),
            equipo_destino_id=str(datos["equipo_destino_id"]),
            monto=int(datos["monto"]),
            aceptada=datos.get("aceptada")
        )

@dataclass
class EventoCaotico:
    """Guarda un evento caótico aleatorio que afecta la partida."""
    tipo: str
    titulo: str
    descripcion: str
    equipo_id: Optional[str] = None
    jugador_id: Optional[int] = None
    efecto: dict[str, Any] = field(default_factory=dict)
    resuelto: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "EventoCaotico":
        return cls(
            tipo=str(datos.get("tipo", "clima")),
            titulo=str(datos.get("titulo", "Evento")),
            descripcion=str(datos.get("descripcion", "")),
            equipo_id=datos.get("equipo_id"),
            jugador_id=datos.get("jugador_id"),
            efecto=dict(datos.get("efecto", {})),
            resuelto=bool(datos.get("resuelto", False))
        )

@dataclass
class ConfigAudio:
    """Configuración persistente de sonido."""
    activado: bool = True
    volumen: float = 0.5

def _cargar_primeras(datos: dict) -> dict:
    """v2.3.5: 1ª divisiones del save. Compat: los saves de la primera v2.3.5 guardaban
    solo la 1ª del país del user en 'liga_1a_pais'."""
    primeras = {str(t): Liga.from_dict(l)
                for t, l in (datos.get("primera_division") or {}).items() if isinstance(l, dict)}
    viejo = datos.get("liga_1a_pais")
    if isinstance(viejo, dict):
        liga = Liga.from_dict(viejo)
        primeras.setdefault(liga.tipo, liga)
    return primeras


@dataclass
class EstadoJuego:
    """
    Estado raíz persistente del juego. Almacena ligas, copas,
    la carrera del usuario y configuración de audio.
    """
    ligas: list[Liga] = field(default_factory=list)
    copas: list[Copa] = field(default_factory=list)
    equipo_usuario_id: Optional[str] = None
    liga_usuario_id: Optional[str] = None
    temporada: int = 1
    mercado: list[OfertaMercado] = field(default_factory=list)
    eventos_pendientes: list[EventoCaotico] = field(default_factory=list)
    audio: ConfigAudio = field(default_factory=ConfigAudio)
    pantalla_actual: Pantalla = Pantalla.MENU
    
    # Historial de campañas pasadas para career_screen
    historial: list[dict[str, Any]] = field(default_factory=list)
    
    # Historial de transferencias realizadas (registro de mercado)
    transfer_log: list[str] = field(default_factory=list)
    
    # Alineación activa elegida por el usuario
    alineacion_activa: Optional[Alineacion] = None

    # v0.7: identidad del director técnico elegida al iniciar carrera
    dt_nombre: str = ""
    dt_nacionalidad: str = ""

    # Persistencia de copa internacional
    copa_tipo: Optional[str] = None
    copa_fase_actual: Optional[str] = None
    copa_grupo_standing: list[Any] = field(default_factory=list)
    copa_bracket: dict[str, Any] = field(default_factory=dict)
    copa_grupo_partidos: list[dict[str, Any]] = field(default_factory=list)
    copa_jornada_grupo: int = 1
    copa_tab: Optional[str] = None
    copa_grupos: dict[str, list[str]] = field(default_factory=dict)
    copa_grupos_standings: dict[str, list[Any]] = field(default_factory=dict)
    copa_bracket_otros: dict[str, Any] = field(default_factory=dict)

    # v0.8.7.5: estado de clasificación del usuario a la copa internacional.
    # Persistirlos evita que, tras un save/load, el historial muestre "Fase de grupos"
    # en lugar de "No clasificado" cuando el usuario no clasificó: el flag se perdía y
    # `copa_user_en_copa` caía al default True en el resumen de temporada.
    copa_clasificado: Optional[bool] = None
    copa_user_en_copa: Optional[bool] = None
    copa_clasificado_motivo: str = ""
    copa_mejor_fase_temp: Optional[str] = None

    # v2.3 (Fase 3): división actual del usuario (1 = primera, 2 = segunda).
    # Persistido para que tras un save/load se restaure correctamente si el user
    # descendió (1→2) o ascendió (2→1) en la temporada anterior.
    liga_usuario_division: int = 1

    # v2.3 (Fase 3): mapa de 2ª divisiones por tipo (betplay/laliga/premier/brasil/argentina).
    # Se carga on-demand al iniciar partida o al cargar save viejo (Fase 8).
    segunda_division: dict[str, Any] = field(default_factory=dict)
    # v2.3.5: mapa de 1ª divisiones por tipo (las 5). Todas se simulan de fondo y se
    # persisten; la del país del user ES su liga cuando él está en 1ª.
    primera_division: dict[str, Any] = field(default_factory=dict)
    # v2.3.6: datos de carrera que no son de una liga: clasificación real a las copas
    # ('copa_ranking' = tabla final de cada 1ª) e historial del Balón de Oro ('balon_oro').
    datos_carrera: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        try:
            alin_dict = None
            if self.alineacion_activa:
                alin_dict = {
                    "titulares": list(self.alineacion_activa.titulares),
                    "formacion": str(self.alineacion_activa.formacion),
                    "convocados": list(self.alineacion_activa.convocados or []),
                }
        except Exception as e_alin:
            logger.error(f"Error al serializar alineación activa: {e_alin}. Ignorando alineación.")
            alin_dict = None

        # Serializar standings de copa convirtiendo objetos Standing a diccionarios
        standings_dict = []
        for st in self.copa_grupo_standing:
            if hasattr(st, 'equipo'):
                standings_dict.append({
                    "equipo": st.equipo,
                    "pj": st.pj,
                    "g": st.g,
                    "e": st.e,
                    "p": st.p,
                    "gf": st.gf,
                    "gc": st.gc,
                    "pts": st.pts
                })
            else:
                standings_dict.append(dict(st))

        # Serializar copa_grupos_standings
        grupos_standings_dict = {}
        for g_name, st_list in self.copa_grupos_standings.items():
            g_list = []
            for st in st_list:
                if hasattr(st, 'equipo'):
                    g_list.append({
                        "equipo": st.equipo,
                        "pj": st.pj,
                        "g": st.g,
                        "e": st.e,
                        "p": st.p,
                        "gf": st.gf,
                        "gc": st.gc,
                        "pts": st.pts
                    })
                else:
                    g_list.append(dict(st))
            grupos_standings_dict[g_name] = g_list

        return {
            "ligas": [l.to_dict() for l in self.ligas],
            "copas": [c.to_dict() for c in self.copas],
            "equipo_usuario_id": self.equipo_usuario_id,
            "liga_usuario_id": self.liga_usuario_id,
            "temporada": self.temporada,
            "mercado": [o.to_dict() for o in self.mercado],
            "eventos_pendientes": [e.to_dict() for e in self.eventos_pendientes],
            "audio": asdict(self.audio),
            "pantalla_actual": self.pantalla_actual.value,
            "historial": list(self.historial),
            "transfer_log": list(self.transfer_log),
            "alineacion_activa": alin_dict,
            "dt_nombre": self.dt_nombre,
            "dt_nacionalidad": self.dt_nacionalidad,
            "copa_tipo": self.copa_tipo,
            "copa_fase_actual": self.copa_fase_actual,
            "copa_grupo_standing": standings_dict,
            "copa_bracket": self.copa_bracket,
            "copa_grupo_partidos": self.copa_grupo_partidos,
            "copa_jornada_grupo": self.copa_jornada_grupo,
            "copa_tab": self.copa_tab,
            "copa_grupos": self.copa_grupos,
            "copa_grupos_standings": grupos_standings_dict,
            "copa_bracket_otros": self.copa_bracket_otros,
            "copa_clasificado": self.copa_clasificado,
            "copa_user_en_copa": self.copa_user_en_copa,
            "copa_clasificado_motivo": self.copa_clasificado_motivo,
            "copa_mejor_fase_temp": self.copa_mejor_fase_temp,
            # v2.3: división actual del usuario (1 o 2)
            "liga_usuario_division": self.liga_usuario_division,
            # v2.3: segunda_division es un dict[tipo] -> dict (cada liga serializada).
            # NO se serializa automáticamente para evitar saves enormes; se regenera
            # on-demand desde los módulos data/segunda_*.py al cargar partida.
            # v2.3.5: las 2ª divisiones y la 1ª del país SÍ se guardan completas. Antes se
            # regeneraban al cargar y se perdían tablas, ascensos y descensos.
            "segunda_division": {t: l.to_dict() for t, l in (self.segunda_division or {}).items() if l},
            "primera_division": {t: l.to_dict() for t, l in (self.primera_division or {}).items() if l},
            "datos_carrera": dict(self.datos_carrera or {}),
        }

    @classmethod
    def from_dict(cls, datos: dict[str, Any]) -> "EstadoJuego":
        try:
            ligas = [Liga.from_dict(l) for l in datos.get("ligas", [])]
            copas = [Copa.from_dict(c) for c in datos.get("copas", [])]
            
            audio_datos = datos.get("audio", {})
            audio = ConfigAudio(
                activado=bool(audio_datos.get("activado", True)),
                volumen=float(audio_datos.get("volumen", 0.5))
            )
            
            pantalla_str = datos.get("pantalla_actual", Pantalla.MENU.value)
            try:
                pantalla = Pantalla(pantalla_str)
            except ValueError:
                pantalla = Pantalla.MENU

            # Cargar alineación activa con fallback tolerante si falla
            alineacion_activa = None
            try:
                alin_datos = datos.get("alineacion_activa")
                if alin_datos:
                    alineacion_activa = Alineacion(
                        titulares=list(alin_datos.get("titulares", [])),
                        formacion=str(alin_datos.get("formacion", "4-3-3")),
                        convocados=list(alin_datos.get("convocados", []) or []),
                    )
            except Exception as e_alin_load:
                logger.error(f"Error recuperable al cargar alineación activa: {e_alin_load}. Usando alineación nula.")
                alineacion_activa = None

            # Partidas sin puestos: el once del usuario se acomoda una vez a los derivados
            try:
                uid = datos.get("equipo_usuario_id")
                if alineacion_activa and uid:
                    eq = next((e for l in ligas for e in l.equipos if uid in (e.id, e.nombre)), None)
                    # solo partidas de verdad viejas: SU club no traía ningún puesto en el archivo
                    suyos = [j for l in datos.get("ligas", []) for e in l.get("equipos", [])
                             if eq and e.get("nombre") == eq.nombre for j in e.get("jugadores", [])]
                    if suyos and not any(j.get("puesto") for j in suyos):
                        from alpha_football.formaciones import acomodar_en_puestos
                        alineacion_activa.titulares = acomodar_en_puestos(
                            alineacion_activa.titulares, eq.jugadores, alineacion_activa.formacion)
            except Exception as e_pst:
                logger.error(f"No se pudo acomodar el once guardado: {e_pst}")

            # Cargar historial y transfer_log con retrocompatibilidad
            hist_cargado = datos.get("historial", [])
            trans_cargado = datos.get("transfer_log", [])
            
            # Si transfer_log está vacío pero el historial tiene strings (debido al bug anterior),
            # movemos esos strings al transfer_log y limpiamos historial.
            if hist_cargado and not trans_cargado:
                if any(isinstance(x, str) for x in hist_cargado):
                    trans_cargado = [x for x in hist_cargado if isinstance(x, str)]
                    hist_cargado = [x for x in hist_cargado if isinstance(x, dict)]

            # Reconstruir Standing de copa
            copa_grupo_standing = []
            for st in datos.get("copa_grupo_standing", []):
                try:
                    from alpha_football.models import Standing
                    copa_grupo_standing.append(Standing(
                        equipo=st.get("equipo", ""),
                        pj=int(st.get("pj", 0)),
                        g=int(st.get("g", 0)),
                        e=int(st.get("e", 0)),
                        p=int(st.get("p", 0)),
                        gf=int(st.get("gf", 0)),
                        gc=int(st.get("gc", 0)),
                        pts=int(st.get("pts", 0))
                    ))
                except Exception:
                    copa_grupo_standing.append(st)

            # Reconstruir copa_grupos_standings
            copa_grupos_standings = {}
            for g_name, st_list in datos.get("copa_grupos_standings", {}).items():
                g_list = []
                for st in st_list:
                    try:
                        from alpha_football.models import Standing
                        g_list.append(Standing(
                            equipo=st.get("equipo", ""),
                            pj=int(st.get("pj", 0)),
                            g=int(st.get("g", 0)),
                            e=int(st.get("e", 0)),
                            p=int(st.get("p", 0)),
                            gf=int(st.get("gf", 0)),
                            gc=int(st.get("gc", 0)),
                            pts=int(st.get("pts", 0))
                        ))
                    except Exception:
                        g_list.append(st)
                copa_grupos_standings[g_name] = g_list

            return cls(
                ligas=ligas,
                copas=copas,
                equipo_usuario_id=datos.get("equipo_usuario_id"),
                liga_usuario_id=datos.get("liga_usuario_id"),
                temporada=int(datos.get("temporada", 1)),
                mercado=[OfertaMercado.from_dict(o) for o in datos.get("mercado", [])],
                eventos_pendientes=[EventoCaotico.from_dict(e) for e in datos.get("eventos_pendientes", [])],
                audio=audio,
                pantalla_actual=pantalla,
                historial=list(hist_cargado),
                transfer_log=list(trans_cargado),
                alineacion_activa=alineacion_activa,
                dt_nombre=str(datos.get("dt_nombre", "")),
                dt_nacionalidad=str(datos.get("dt_nacionalidad", "")),
                copa_tipo=datos.get("copa_tipo"),
                copa_fase_actual=datos.get("copa_fase_actual"),
                copa_grupo_standing=copa_grupo_standing,
                copa_bracket=datos.get("copa_bracket", {}),
                copa_grupo_partidos=datos.get("copa_grupo_partidos", []),
                copa_jornada_grupo=int(datos.get("copa_jornada_grupo", 1)),
                copa_tab=datos.get("copa_tab"),
                copa_grupos=datos.get("copa_grupos", {}),
                copa_grupos_standings=copa_grupos_standings,
                copa_bracket_otros=datos.get("copa_bracket_otros", {}),
                copa_clasificado=datos.get("copa_clasificado"),
                copa_user_en_copa=datos.get("copa_user_en_copa"),
                copa_clasificado_motivo=str(datos.get("copa_clasificado_motivo", "")),
                copa_mejor_fase_temp=datos.get("copa_mejor_fase_temp"),
                # v2.3: división del usuario (default 1) + segunda_division se regenera
                # on-demand desde los módulos data/segunda_*.py (ver menu.py).
                liga_usuario_division=int(datos.get("liga_usuario_division", 1)),
                segunda_division={
                    str(t): Liga.from_dict(l)
                    for t, l in (datos.get("segunda_division") or {}).items() if isinstance(l, dict)
                },
                primera_division=_cargar_primeras(datos),
                datos_carrera=dict(datos.get("datos_carrera") or {}),
            )
        except Exception as e:
            logger.critical(f"Error crítico al deserializar EstadoJuego: {e}. Retornando estado vacío.")
            return cls()

    def liga_por_id(self, liga_id: str) -> Optional[Liga]:
        for liga in self.ligas:
            if liga.tipo == liga_id or liga.nombre.lower() == liga_id.lower():
                return liga
        return None

    def equipo_usuario(self) -> Optional[Equipo]:
        if not self.equipo_usuario_id:
            return None
        for l in self.ligas:
            for eq in l.equipos:
                if eq.id == self.equipo_usuario_id or eq.nombre == self.equipo_usuario_id:
                    return eq
        return None

    def todos_los_equipos(self) -> list[Equipo]:
        equipos = []
        for l in self.ligas:
            equipos.extend(l.equipos)
        return equipos

    def equipo_por_id(self, equipo_id: str) -> Optional[Equipo]:
        for eq in self.todos_los_equipos():
            if eq.id == equipo_id or eq.nombre == equipo_id:
                return eq
        return None


@dataclass
class Alineacion:
    """
    Alineación/Formación de los 11 titulares elegidos por el usuario.
    Guarda los índices de los jugadores dentro de la plantilla del equipo.
    """
    titulares: list[int] = field(default_factory=list)   # Índices en equipo.jugadores (11)
    formacion: str = "4-3-3"
    # v2.3 (Fase 3 + Fase 9): 10 suplentes CONVOCADOS fijos (los que pueden entrar
    # en el menú táctico del partido en vivo). El resto del equipo son RESERVAS y
    # no aparecen ni en el banquillo. Retrocompatible: si la lista está vacía,
    # se re-deriva automáticamente con `formaciones.auto_convocados`.
    convocados: list[int] = field(default_factory=list)  # Índices en equipo.jugadores (10)

    def esta_completa(self) -> bool:
        """Determina si se han seleccionado exactamente 11 jugadores."""
        try:
            return len(self.titulares) == 11
        except Exception as e:
            logger.error(f"Error en esta_completa: {e}")
            return False

    def conteo_por_posicion(self, jugadores: list) -> dict[str, int]:
        """Cuenta cuántos jugadores titulares hay por cada posición táctica."""
        conteo = {"POR": 0, "DEF": 0, "MED": 0, "DEL": 0}
        try:
            for idx in self.titulares:
                if 0 <= idx < len(jugadores):
                    pos = jugadores[idx].posicion
                    if pos in conteo:
                        conteo[pos] += 1
        except Exception as e:
            logger.error(f"Error al contar posiciones: {e}")
        return conteo

    def es_valida(self, jugadores: list) -> bool:
        """
        Validación flexible (red de seguridad para no bloquear la edición manual):
        exactamente 11 titulares, 1 Portero, al menos 3 DEF, 2 MED y 1 DEL.
        Sirve para CUALQUIER formación del registro.
        """
        try:
            if len(self.titulares) != 11:
                return False
            c = self.conteo_por_posicion(jugadores)
            return c["POR"] == 1 and c["DEF"] >= 3 and c["MED"] >= 2 and c["DEL"] >= 1
        except Exception as e:
            logger.error(f"Error al validar alineación: {e}. Retornando False por seguridad.")
            return False

    def cumple_formacion(self, jugadores: list, formacion: Optional[str] = None) -> bool:
        """True si el conteo por posición coincide EXACTO con las cuotas de la formación."""
        try:
            from alpha_football.formaciones import cuotas as _cuotas
            objetivo = _cuotas(formacion or self.formacion)
            c = self.conteo_por_posicion(jugadores)
            return all(c.get(pos, 0) == n for pos, n in objetivo.items())
        except Exception as e:
            logger.error(f"Error al validar cuotas de formación: {e}")
            return self.es_valida(jugadores)


def misma_liga(estado: dict, club_a, club_b) -> bool:
    """True si dos clubes juegan en la misma liga (país + división) de la partida."""
    def _liga(club):
        if club is None:
            return None
        ligas = [estado.get('liga')]
        for clave in ('primera_division', 'segunda_division'):
            ligas += list((estado.get(clave) or {}).values())
        for liga in ligas:
            if liga is None:
                continue
            for eq in getattr(liga, 'equipos', []) or []:
                if eq is club or (getattr(eq, 'id', None) is not None and getattr(eq, 'id') == getattr(club, 'id', None)):
                    return (getattr(liga, 'tipo', ''), int(getattr(liga, 'division', 1) or 1))
        return None
    return _liga(club_a) == _liga(club_b)


def ajustar_goles_por_liga(jugador, estado: dict, origen, destino) -> None:
    """Al cambiar de liga, los goles de la liga actual vuelven a cero; el total (`goles`) no se toca."""
    try:
        if jugador is None or origen is None or destino is None:
            return
        if not misma_liga(estado, origen, destino):
            jugador.goles_liga = 0
    except Exception as e:
        logger.error(f"No se pudieron ajustar los goles por liga de {getattr(jugador, 'nombre', '?')}: {e}")


def alineacion_por_defecto(equipo: Equipo) -> Alineacion:
    """
    Genera la alineación por defecto: v2.3.5 el mejor once del 4-3-3 (cada uno en su
    puesto) y los 10 mejores suplentes. Antes eran los 11 primeros de la lista, que
    ponía defensas de delanteros.
    """
    try:
        if not equipo or not equipo.jugadores:
            return Alineacion(titulares=[], formacion="4-3-3")
        from alpha_football import formaciones as F  # perezoso: formaciones no importa models
        f = _ED.formacion_de(equipo)
        alin = Alineacion(titulares=F.mejor_once(equipo.jugadores, f), formacion=f)
        F.normalizar_convocados(alin, equipo.jugadores)
        return alin
    except Exception as e:
        logger.error(f"Error al generar alineación por defecto: {e}. Usando alineación vacía.")
        return Alineacion(titulares=[], formacion="4-3-3")
