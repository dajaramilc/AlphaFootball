# -*- coding: utf-8 -*-
"""
alpha_football/engine.py

Motor de simulacion de partidos:
- Resuelve ataques y goles minuto a minuto.
- Parametros calibrados para ~1.2-1.5 goles por equipo por partido.
- Logica de tabla de posiciones (Liga BetPlay).

Cambio clave respecto al prototipo original:
  SIGMA_CHOQUE = 30.0  (era 12)
  Con sigma=12 y UMBRAL_GOL=38, la tasa de goles era < 0.1 goles/partido.
  Con sigma=30 se obtiene ~10% por oportunidad → ~1.3 goles/equipo/partido.
"""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from typing import Any, Optional

from alpha_football.edicion import formacion_de
logger = logging.getLogger(__name__)
from alpha_football.sanciones import sancionado as _sancionado  # noqa: E402  sanción de la competición que se juega
from alpha_football import posiciones as _P  # noqa: E402
from alpha_football import incidentes_partido as _inc  # noqa: E402
from alpha_football import duelos as _D  # noqa: E402
from alpha_football.ambiente import MINUTO_AHOGO as _MINUTO_AHOGO  # noqa: E402

# ── Parametros tacticos ───────────────────────────────────────────────────────
# v0.7: "anchelottismo" es la tactica equilibrada: bono_estilo devuelve 1.0 contra
# cualquiera; su ventaja es la consistencia + la sinergia con la formacion (synergy_equipo).
# v3.3.0: los 9 estilos y su matriz viven en estilos.py (re-exportados aquí).
from alpha_football.estilos import ESTILOS_DT, ESTILO_VENTAJA, NOMBRE_ESTILO, DESC_ESTILO  # noqa: E402

RASGOS: list[str] = ["regateador", "lider", "rustico", "pulmon_de_hierro"]

# v2.5.0: MENTALIDAD (cuánto arriesga el equipo). Eje aparte del estilo (piedra-papel-tijera).
# prob = ataques generados, atk/def = multiplicadores del duelo, def_goleador = % de goles de
# defensas (None = cualquiera de los 10 de campo, uniforme).
MENTALIDADES: list[str] = ["autobus", "defensiva", "normal", "ofensiva", "todo_o_nada"]
NOMBRE_MENTALIDAD: dict[str, str] = {
    "autobus": "AUTOBÚS", "defensiva": "DEFENSIVA", "normal": "NORMAL",
    "ofensiva": "OFENSIVA", "todo_o_nada": "TODO O NADA",
}
EFECTO_MENTALIDAD: dict[str, dict] = {
    "autobus":     {"prob": 0.60, "atk": 0.85, "def": 1.30, "def_goleador": 0.00},
    "defensiva":   {"prob": 0.85, "atk": 0.95, "def": 1.12, "def_goleador": 0.08},
    "normal":      {"prob": 1.00, "atk": 1.00, "def": 1.00, "def_goleador": 0.08},
    "ofensiva":    {"prob": 1.15, "atk": 1.05, "def": 0.92, "def_goleador": 0.15},
    "todo_o_nada": {"prob": 1.35, "atk": 1.10, "def": 0.78, "def_goleador": None},
}


def normalizar_mentalidad(m) -> str:
    """Mentalidad válida (cualquier valor desconocido → 'normal')."""
    return m if m in EFECTO_MENTALIDAD else "normal"


def _decidir_mentalidad(d: float, minuto: int, goles_propios: int, goles_rival: int, es_local: bool) -> str:
    """
    v2.5.0: mentalidad de la IA. `d` = media del once propio − la del rival.
    Base por diferencia de nivel (+2 de local) y, desde cierto minuto, según el marcador.
    """
    try:
        dif = goles_propios - goles_rival
        if dif <= -3:
            return "normal"                       # se rinde
        if dif < 0:
            if minuto >= 82:
                return "todo_o_nada"
            if minuto >= 70:
                return "ofensiva"
        if dif == 1:
            if minuto >= 85 and d < 0:
                return "autobus"
            if minuto >= 75:
                return "defensiva"
        base = d + (2 if es_local else 0)
        if base <= -14 and not es_local:
            return "autobus"
        if base <= -8:
            return "defensiva"
        if base >= 8:
            return "ofensiva"
        return "normal"
    except Exception:
        return "normal"


def mentalidad_ia(equipo, rival, minuto: int, goles_propios: int, goles_rival: int, es_local: bool) -> str:
    """v2.5.0: mentalidad que elegiría la IA para `equipo` en este momento del partido."""
    try:
        return _decidir_mentalidad(_media_once(equipo) - _media_once(rival), minuto,
                                   goles_propios, goles_rival, es_local)
    except Exception:
        return "normal"


AUTOBUS_CANSADO: int = 60          # desde aquí el autobús solo da la mitad de su defensa extra
TODO_O_NADA_DESDE: int = 75        # desde aquí, si va perdiendo, todo o nada genera más ocasiones
BONO_TODO_O_NADA: float = 1.15


def _efecto_mentalidad(ment: str, minuto: int, ventaja: int) -> dict:
    """Efecto de la mentalidad en este minuto (`ventaja` = goles propios − del rival)."""
    ef = EFECTO_MENTALIDAD.get(ment, EFECTO_MENTALIDAD["normal"])
    if ment == "autobus" and minuto > AUTOBUS_CANSADO:
        return {**ef, "def": 1.0 + (ef["def"] - 1.0) / 2}
    if ment == "todo_o_nada" and minuto >= TODO_O_NADA_DESDE and ventaja < 0:
        return {**ef, "prob": ef["prob"] * BONO_TODO_O_NADA}
    return ef


# La IA reacciona durante el partido (solo para ESE partido)
PROB_REACCION: float = 0.50        # cambiar de estilo en el descanso si el DT no tiene calificación
PROB_FORMACION: float = 0.25       # por minuto, perdiendo por 2+: sacar un defensa y meter un delantero
MINUTO_FORMACION: int = 60
MIN_DEFENSAS: int = 3              # con menos defensas en cancha ya no sacrifica otro
_LIBRETO: list[str] = [
    "{dt} pateó una nevera y cambió el libreto: ahora juegan a {e}.",
    "{dt} rompió la pizarra en el camerino. La segunda mitad es {e}.",
    "{dt} vio un video de diez segundos y decretó: desde ya, {e}.",
]
_AL_ATAQUE: list[str] = [
    "{dt} se arremanga: sale {s}, entra {e}. ¡A defender que se encargue Dios!",
    "{dt} quema las naves: afuera {s}, adentro {e} para atacar.",
]

# ── Parametros de simulacion ──────────────────────────────────────────────────
# Probabilidad de que ocurra un evento de ataque por equipo por minuto
PROB_ATAQUE: float = 0.165

# Sigma de la distribucion gaussiana en resolver_choque.
# Valor original 12 → casi cero goles por partido.
# Valor calibrado 30 → ~10% de conversion por oportunidad → ~1.3 goles/equipo/partido.
SIGMA_CHOQUE: float = 30.0

UMBRAL_GOL:  float = 39.0   # diff > umbral → remate a puerta (lo decide el arquero)
UMBRAL_TIRO: float = 29.0   # diff > umbral → tiro (no convierte)

# Envión tras un gol (multiplica el ataque del equipo que anotó; no se acumula)
ENVION_FACTOR: float = 1.08
ENVION_MINUTOS: int = 5
ENVION_TRIBUNA: float = 1.12       # el local que empata desde ENVION_TRIBUNA_DESDE, hasta el final
ENVION_TRIBUNA_DESDE: int = 75
PROB_FRASE_ENVION: float = 0.35

# Multiplicador de ataque para el equipo local (ventaja de cancha ~6%)
VENTAJA_LOCAL: float = 1.06

# v2.3.6: realismo. Antes la diferencia bruta ataque-defensa crecía sin freno con la
# brecha de media (un 87 vs un 70 ganaba el 100% y el 58% de las veces por 7+ goles).
# Ahora esa diferencia se COMPRIME alrededor del valor típico de un duelo parejo, así
# el favorito sigue ganando la mayoría pero el pequeño puede sorprender.
DIFF_REFERENCIA: float = 7.0     # diff bruta media de un duelo entre equipos parejos
COMPRESION_DIFF: float = 0.40    # cuánto pesa la ventaja individual sobre esa referencia
# Lo que pesa la diferencia de media entre los dos onces (se suma a las ocasiones de cada uno, fuera
# de la compresión para no agrandar de paso estilos, mentalidad y localía).
PESO_MEDIA: float = 0.05
# Suerte del día por equipo (se suma a sus ocasiones) y "batacazo" del pequeño.
SUERTE_SIGMA: float = 5.0
PROB_BATACAZO: float = 0.15      # prob. de que el equipo claramente inferior tenga su día
BONO_BATACAZO: float = 12.0
BRECHA_BATACAZO: float = 3.0     # diferencia de media (once titular) para ser "pequeño"
# Freno a las goleadas: con +3 o más el que gana levanta el pie (menos ocasiones).
FRENO_GOLEADA: float = 0.55
# v4.4.0: minutos de adición al final (sorteados por partido) y +25% de ocasiones en ellos.
ADICION: tuple = (3, 10)
BONO_GOL_ADICION: float = 1.25

from alpha_football import reloj_partido as _RJ  # noqa: E402
from alpha_football.partido_ctx import MAX_ADICION as _MAX_ADICION  # noqa: E402
from alpha_football.partido_ctx import (  # noqa: E402  v4.0.0
    aplicar_evento as _aplicar_evento, mult_bajas as _mult_bajas,
    clave as _clave)
from alpha_football import ordenes as _O  # noqa: E402
from alpha_football import posesion as _PO  # noqa: E402
from alpha_football import carriles as _C  # noqa: E402
from alpha_football import fantasia as _F  # noqa: E402
from alpha_football.capitan import factor as _factor_capitan  # noqa: E402
from alpha_football.energia import (  # noqa: E402  v4.0.0
    gasto_por_minuto as _gasto_por_minuto,
    PROB_LESION_90, factor_lesion, duracion_lesion)

# v4.0.0: incidencias dentro del partido (probabilidades por equipo y minuto).
PROB_AMARILLA_MIN: float = 3.5 / 180
PROB_ROJA_MIN: float = 0.15 / 180
PROB_PENAL_GOL: float = 0.07        # fracción de los goles que son de penal (no suma goles)
PROB_PENAL_FALLADO: float = 0.06 / 180
PROB_PALO: float = 0.08             # de los tiros fuera, los que dan en el palo ('ocasion')
PROB_FALTA_MIN: float = 0.03        # falta peligrosa (solo comentario)
PROB_CAMBIO_IA_MIN: float = 0.3
MINUTO_CAMBIOS_IA: tuple = (55, 85)   # la IA hace 4-5 cambios (antes 3-5, y a veces menos)


_SIN_PLAN: dict = {"libre": "directo", "esquina": "segundo", "suben": 1}


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class Jugador:
    nombre:   str
    apellido: str
    posicion: str
    ataque:   int
    defensa:  int
    fisico:   int
    tecnica:  int
    mental:   int
    moral:    int = 70
    rasgo:    Optional[str] = None
    lesion_dias: int = 0

    @property
    def nombre_completo(self) -> str:
        return f"{self.nombre} {self.apellido}"

    @property
    def overall(self) -> int:
        return (self.ataque + self.defensa + self.fisico + self.tecnica + self.mental) // 5

    def poder_ataque_efectivo(self, mult: float = 1.0) -> float:
        base = (self.ataque + self.tecnica * 0.5 + self.fisico * 0.3) * (self.moral / 70)
        if self.rasgo == "regateador":       base *= 1.15
        if self.rasgo == "pulmon_de_hierro": base *= 1.05
        return base * mult

    def poder_defensa_efectivo(self, mult: float = 1.0) -> float:
        base = (self.defensa + self.fisico * 0.5 + self.mental * 0.3) * (self.moral / 70)
        if self.rasgo == "rustico": base *= 1.20
        if self.rasgo == "lider":   base *= 1.08
        return base * mult


@dataclass
class Equipo:
    nombre:    str
    ciudad:    str
    estrellas: float
    estilo_dt: str
    balance:   int
    jugadores: list = field(default_factory=list)
    alineacion_activa: Optional[Any] = None

    @property
    def id(self) -> str:
        """Generador de identificador único de equipo basado en su nombre."""
        try:
            return self.nombre.lower().replace(" ", "_")
        except Exception:
            return "equipo_desconocido"

    @property
    def once_disponible(self) -> list:
        """
        Retorna los 11 jugadores iniciales si el usuario definió una alineación activa válida,
        o cae de vuelta a los jugadores no lesionados.
        """
        try:
            if self.alineacion_activa:
                titulares_indices = self.alineacion_activa.titulares
                disp = []
                for idx in titulares_indices:
                    if 0 <= idx < len(self.jugadores):
                        j = self.jugadores[idx]
                        if j.lesion_dias == 0:
                            disp.append(j)
                if disp:
                    return disp
        except Exception as e_alin:
            # Resiliencia: si hay error con alineacion_activa, usamos el flujo por defecto
            pass

        disp = [j for j in self.jugadores if j.lesion_dias == 0]
        return disp if disp else self.jugadores

    def promedio_ataque(self, mult: float = 1.0) -> float:
        j = self.once_disponible
        return sum(x.poder_ataque_efectivo(mult) for x in j) / max(len(j), 1)

    def promedio_defensa(self, mult: float = 1.0) -> float:
        j = self.once_disponible
        return sum(x.poder_defensa_efectivo(mult) for x in j) / max(len(j), 1)

    def promedio_tecnica_mental(self) -> float:
        j = self.once_disponible
        return sum((x.tecnica + x.mental) / 2 for x in j) / max(len(j), 1)

    def jugador_estrella(self) -> Jugador:
        return max(self.jugadores, key=lambda j: j.overall)

    def ovr_promedio(self) -> int:
        if not self.jugadores:
            return 0
        return sum(j.overall for j in self.jugadores) // len(self.jugadores)


@dataclass
class Resultado:
    equipo_local:     str
    equipo_visitante: str
    goles_local:      int
    goles_visitante:  int
    eventos:          list = field(default_factory=list)  # Lista de eventos ocurridos en el partido
    ctx:              Any = None                          # v4.0.0: EstadoPartido final (partido_ctx)
    notas:            dict = field(default_factory=dict)  # v4.0.0: {clave jugador: nota final}

    def ganador(self) -> Optional[str]:
        if self.goles_local > self.goles_visitante: return self.equipo_local
        if self.goles_visitante > self.goles_local: return self.equipo_visitante
        return None


@dataclass
class Standing:
    equipo: str
    pj: int = 0
    g:  int = 0
    e:  int = 0
    p:  int = 0
    gf: int = 0
    gc: int = 0
    pts: int = 0

    @property
    def dg(self) -> int:
        return self.gf - self.gc


# ── Tactica ───────────────────────────────────────────────────────────────────

def bono_estilo(estilo_atk: str, estilo_def: str) -> float:
    """Bonus/malus tactico (matriz de 9 estilos): ±6%, para que el estilo no pese más que la plantilla."""
    if estilo_def in ESTILO_VENTAJA.get(estilo_atk, ()): return 1.06
    if estilo_atk in ESTILO_VENTAJA.get(estilo_def, ()): return 0.94
    return 1.0


def synergy_equipo(equipo, once: Optional[list] = None, con_clave: bool = True) -> float:
    """
    Multiplicador de ataque por SINERGIA entre la formación elegida y la táctica del equipo,
    más la FAMILIARIDAD acumulada con esa táctica (jugar mucho una táctica con buenos
    resultados la potencia, hasta poder superar el bonus base de la formación).

    Devuelve un factor en [0.97, 1.09], por ±4% de los puestos clave del estilo. Resiliente: 1.0 si faltan datos.
    """
    try:
        estilo = getattr(equipo, "estilo_dt", "") or ""
        alin = getattr(equipo, "alineacion_activa", None)
        formacion = getattr(alin, "formacion", None) if alin else None
        syn = 1.0
        # Bonus si la táctica es una de las afines de la formación (v4.7.0: hasta 4).
        # OJO: el motor amplifica mucho los multiplicadores de ataque (umbral gaussiano),
        # así que los bonos son pequeños a propósito (sinergia plena ~ +35% goles, no x2).
        if formacion and estilo:
            try:
                from alpha_football.formaciones import afines as _afines
                if estilo in _afines(formacion):
                    syn += 0.035
            except Exception:
                pass
        # Bonus por familiaridad (0..1 -> hasta +0.05)
        fam = getattr(equipo, "tactica_familiaridad", None) or {}
        try:
            syn += min(0.05, max(0.0, float(fam.get(estilo, 0.0))) * 0.05)
        except Exception:
            pass
        syn = max(0.97, min(1.09, syn))
        if not con_clave:   # durante el partido el bono sale de los que están en cancha
            return syn
        # Puestos clave del estilo: hasta ±4%
        try:
            from alpha_football.formaciones import puestos_detalle
            syn *= 1.0 + _P.bono_clave(estilo, once or _once_titular(equipo), puestos_detalle(formacion or "4-3-3"))
        except Exception as e_cl:
            logger.debug(f"bono de puestos clave: {e_cl}")
        return syn
    except Exception:
        return 1.0


def actualizar_familiaridad(equipo, gano: bool, empato: bool) -> None:
    """
    Sube la familiaridad del equipo con la táctica que jugó (más si ganó), con leve decay
    de las demás. Acumulador 0..1. Se llama tras el partido del usuario.
    """
    try:
        fam = getattr(equipo, "tactica_familiaridad", None)
        if fam is None:
            fam = {}
            setattr(equipo, "tactica_familiaridad", fam)
        estilo = getattr(equipo, "estilo_dt", "") or ""
        if not estilo:
            return
        inc = 0.06 if gano else (0.02 if empato else 0.0)
        fam[estilo] = max(0.0, min(1.0, fam.get(estilo, 0.0) + inc))
        # Leve decay de las otras tácticas (se "olvida" lo que no se practica)
        for k in list(fam.keys()):
            if k != estilo:
                fam[k] = max(0.0, fam[k] - 0.01)
    except Exception:
        pass


def _prob_penal(jugador) -> float:
    """Probabilidad de convertir un penal según el atributo `penales` del jugador."""
    try:
        pen = getattr(jugador, "penales", 0) or 60
    except Exception:
        pen = 60
    return max(0.30, min(0.92, 0.55 + (pen - 60) * 0.006))


def tanda_penales_jugadores(cobradores_local: list, cobradores_vis: list,
                            rng: Optional[object] = None) -> tuple[bool, str, list]:
    """
    Resuelve una tanda de penales usando el atributo `penales` de los cobradores elegidos.
    5 rondas + muerte súbita. Devuelve (gana_local, "X-Y", secuencia).
    `secuencia` es una lista de dicts con la info de cada disparo:
        {'ronda': int, 'local_mete': bool, 'visitante_mete': bool,
         'cobrador_local': str|None, 'cobrador_visitante': str|None}
    """
    azar = rng or random
    cl = list(cobradores_local) or [None]
    cv = list(cobradores_vis) or [None]

    def _mete(j) -> bool:
        return azar.random() < (_prob_penal(j) if j is not None else 0.55)

    def _nombre(j) -> Optional[str]:
        if j is None:
            return None
        try:
            return getattr(j, 'apellido', None) or getattr(j, 'nombre_completo', None) or str(j)
        except Exception:
            return str(j)

    gl = gv = 0
    secuencia: list = []
    for i in range(5):
        idx_l = i % len(cl)
        idx_v = i % len(cv)
        c_l = cl[idx_l]
        c_v = cv[idx_v]
        mete_l = _mete(c_l)
        mete_v = _mete(c_v)
        if mete_l:
            gl += 1
        if mete_v:
            gv += 1
        secuencia.append({
            'ronda': i + 1,
            'local_mete': mete_l,
            'visitante_mete': mete_v,
            'cobrador_local': _nombre(c_l),
            'cobrador_visitante': _nombre(c_v),
        })

    ronda = 5
    while gl == gv and ronda < 30:
        idx_l = ronda % len(cl)
        idx_v = ronda % len(cv)
        c_l = cl[idx_l]
        c_v = cv[idx_v]
        a = _mete(c_l)
        b = _mete(c_v)
        gl, gv = gl + a, gv + b                    # si los dos meten, cuenta: 6-5, no 5-4
        ronda += 1
        secuencia.append({
            'ronda': ronda,
            'local_mete': a,
            'visitante_mete': b,
            'cobrador_local': _nombre(c_l),
            'cobrador_visitante': _nombre(c_v),
        })
    if gl == gv:  # tope de seguridad para no colgar
        gl += 1 if azar.random() < 0.5 else 0
        gv += 1 if gl == gv else 0
    return (gl > gv), f"{gl}-{gv}", secuencia


# ── Nucleo de simulacion ──────────────────────────────────────────────────────

def resolver_choque(
    atk:        float,
    def_:       float,
    estilo_atk: str,
    estilo_def: str,
    suerte:     float = 0.0,
    k_tecnica:  float = 1.0,
) -> str:
    """
    Resuelve un duelo 1v1 atacante-defensor.
    Retorna 'puerta' (lo decide el arquero), 'tiro' (se va afuera) o 'defensa'.
    v2.3.6: la ventaja bruta se comprime hacia DIFF_REFERENCIA (ver arriba) y se suma
    la suerte del día del equipo atacante.
    """
    poder = atk * bono_estilo(estilo_atk, estilo_def)
    bruto = poder - def_
    diff  = (DIFF_REFERENCIA + COMPRESION_DIFF * k_tecnica * (bruto - DIFF_REFERENCIA)
             + suerte + random.gauss(0.0, SIGMA_CHOQUE))
    if diff > UMBRAL_GOL:  return "puerta"
    if diff > UMBRAL_TIRO: return "tiro"
    return "defensa"


def _once_titular(equipo: Equipo) -> list:
    """
    Devuelve los 11 jugadores que están efectivamente en la cancha.
    Prioriza la alineación activa (titulares) si está completa y sin lesionados;
    si no, completa con los primeros 11 no lesionados disponibles.
    Esto evita que los suplentes del banco marquen goles (v0.8.1).
    """
    try:
        jugadores = list(getattr(equipo, "jugadores", []) or [])
        alin = getattr(equipo, "alineacion_activa", None)
        if alin and getattr(alin, "titulares", None):
            disp = []
            huecos = []      # slots sin titular disponible
            usados = set()
            for idx in alin.titulares:
                j = jugadores[idx] if 0 <= idx < len(jugadores) and idx not in usados else None
                if j is not None and getattr(j, "lesion_dias", 0) == 0 and not _sancionado(j):
                    disp.append(j)
                    usados.add(idx)
                else:
                    huecos.append(len(disp) + len(huecos))
                if len(disp) == 11:
                    return disp
            # Faltan titulares: cada hueco lo cubre quien más rinda en ese puesto
            from alpha_football.formaciones import cubrir, puestos_detalle
            detalle = puestos_detalle(getattr(alin, "formacion", None) or formacion_de(equipo))
            slots = (huecos + list(range(len(disp) + len(huecos), 11)))[:11 - len(disp)]
            libres = [i for i, j in enumerate(jugadores)
                      if j not in disp and getattr(j, "lesion_dias", 0) == 0 and not _sancionado(j)]
            libres.sort(key=lambda i: getattr(jugadores[i], "overall", 0), reverse=True)
            puestos_vacios = [(s, detalle[s]) for s in slots]
            entran = cubrir(puestos_vacios, libres, jugadores, lambda x: getattr(x, "overall", 0))
            for s in sorted(entran):
                disp.insert(s, jugadores[entran[s]])
            if len(disp) == 11:
                return disp
        # Fallback (equipos de la IA sin alineación): v2.3.6 el mejor 4-3-3 disponible.
        # Antes eran "los primeros 11 de la lista", y como las plantillas vienen
        # ordenadas por posición la IA jugaba con 2 porteros, 7 defensas y 0 delanteros.
        no_lesionados = [j for j in jugadores if getattr(j, "lesion_dias", 0) == 0 and not _sancionado(j)]
        if len(no_lesionados) >= 11:
            try:
                from alpha_football.formaciones import mejor_once
                from alpha_football.energia import puntaje_once
                once = [no_lesionados[i] for i in mejor_once(no_lesionados, formacion_de(equipo), puntaje=puntaje_once)]
                if len(once) == 11:
                    return once
            except Exception as e_once:
                logger.debug(f"mejor_once falló para {getattr(equipo, 'nombre', '?')}: {e_once}")
            return no_lesionados[:11]
        return no_lesionados or list(jugadores)[:11]
    except Exception as e:
        try:
            return list(getattr(equipo, "jugadores", []))[:11]
        except Exception:
            return []


def _media_once(equipo) -> float:
    """Media (OVR) del once que está en la cancha."""
    return _media(_once_titular(equipo))


def _media(once: list) -> float:
    return sum(getattr(j, 'overall', 60) for j in once) / max(1, len(once))


def sortear_suerte(local, visitante, rng=None, brecha: Optional[float] = None,
                   poseidos: Optional[list] = None) -> tuple[float, float]:
    """
    v2.3.6: suerte del día de cada equipo para UN partido (se suma a sus ocasiones).
    Si hay un favorito claro, el pequeño tiene PROB_BATACAZO de tener "su día"; si le toca, su lado ('l'/'v') se agrega a `poseidos`.
    """
    azar = rng or random
    sl = azar.gauss(0.0, SUERTE_SIGMA)
    sv = azar.gauss(0.0, SUERTE_SIGMA)
    try:
        if brecha is None:
            brecha = _media_once(local) - _media_once(visitante)
    except Exception:
        brecha = 0.0
    if abs(brecha) >= BRECHA_BATACAZO and azar.random() < PROB_BATACAZO:
        if brecha > 0:
            sv += BONO_BATACAZO
        else:
            sl += BONO_BATACAZO
        if poseidos is not None:
            poseidos.append('v' if brecha > 0 else 'l')
    return sl, sv


_POSEIDOS = (
    "¡Hoy están poseídos! Los de {e} corren como si les debieran tres quincenas.",
    "¡Hoy están poseídos! Alguien le echó algo al tinto de {e} y no fue azúcar.",
    "¡Hoy están poseídos! {e} juega como si la abuela estuviera mirando desde la tribuna.",
    "¡Hoy están poseídos! A {e} se le metió el diablo en los guayos.",
)


def evento_poseidos(lado: str, equipo) -> dict:
    """Avisa en el relato que el equipo chico tiene su día."""
    return {"minuto": random.randint(3, 15), "tipo": "poseidos", "lado": lado,
            "equipo_id": getattr(equipo, "id", None),
            "detalle": random.choice(_POSEIDOS).format(e=getattr(equipo, "nombre", "el chico"))}


def _probs_ataque(local: Equipo, visitante: Equipo, jug_l: Optional[list] = None,
                  jug_v: Optional[list] = None) -> tuple[float, float]:
    """
    Probabilidades de ataque por minuto basadas en posesion (tecnica+mental).
    El equipo local recibe el bonus VENTAJA_LOCAL sobre su tecnica/mental.
    Solo cuentan los que juegan (`jug_l`/`jug_v`; si faltan, el once): los suplentes no dan ni quitan.
    """
    def tm(once):
        return sum((j.tecnica + j.mental) / 2.0 for j in once) / len(once) if once else 0.0
    pos_l = tm(jug_l or _once_titular(local)) * VENTAJA_LOCAL
    pos_v = tm(jug_v or _once_titular(visitante))
    total = pos_l + pos_v or 1.0
    prob_l = PROB_ATAQUE * (pos_l / total) * 2
    prob_v = PROB_ATAQUE * (pos_v / total) * 2
    return prob_l, prob_v


# ── Narrativa (texto plano, sin colorama) ─────────────────────────────────────

_ATAQUE: list[str] = [
    "{j} gambetea dos rivales y dispara...",
    "{j} recibe de espaldas, gira y remata...",
    "{j} queda mano a mano ante el portero...",
    "{j} remata de volea desde el borde del area...",
    "{j} corre solo tras un pase filtrado de {a}...",
    "{j} recoge el rebote y define rapido...",
    "{j} entra en el area con descaro...",
    # v4.0.0: más variedad
    "{j} tira una pared con {a} en la frontal y encara...",
    "{j} arranca desde mitad de cancha a toda velocidad...",
    "{j} aprovecha un error en la salida rival...",
    "{j} llega de segunda linea y saca el zapatazo...",
    "{j} baja el balon con el pecho y prepara el remate...",
    "{j} desborda por la banda y busca el arco...",
    # de aquí en adelante solo salen con el azar propio de la jugada (ver _variar)
    "{a} cambia el frente de banda a banda y {j} la controla...",
    "{a} la deja de taco y {j} queda solo...",
    "{a} llega al fondo, la cede atrás y {j} le pega...",
    "{a} saca de banda largo al área y {j} la busca...",
    "{a} pega un pelotazo desde su arco y {j} la gana...",
    "Contragolpe de dos contra uno: {a} se la da a {j}...",
    "{j} le hace un caño al defensa y encara...",
    "{j} le hace un sombrero al defensa y remata...",
    "{j} amaga con una bicicleta y sale disparado...",
    "{j} pisa la pelota, gira en ruleta y sale...",
]
_GOL: list[str] = [
    "GOOOOOL! {j} no perdona para {eq}!",
    "GOOOOOL! {j} define con clase — {eq} enloquece!",
    "GOOOL! La pelota toca el palo... y entra! {j}!",
    "GOOOL! {j} engana al portero — pura magia!",
    "GOOOOL! {eq} se va al frente con {j}!",
    "GOOOOL! {j} la manda al rincon, imposible para el portero!",
    # v4.0.0: más variedad
    "GOOOL! Golazo de {j}, la clava en el angulo para {eq}!",
    "GOOOL! {j} la empuja en el segundo palo!",
    "GOOOOL! {j} se saca un defensor de encima y define cruzado!",
    "GOOOL! Remate seco de {j}, la red se infla — {eq} celebra!",
    "GOOOL! {j} picándola ante la salida del portero! Que atrevimiento!",
]
# El gol de jugada se cuenta entero: (cómo llegó, con qué la mete, la frase). `ui/jugadas_vivas.py` dibuja lo primero y
# `ui/gol_animado.py` lo segundo. {a} da el pase, {j} marca.
_GOL_CON_PASE: list[tuple] = [
    ("desborde", "cabezazo", "{a} corre por la banda, levanta el centro y {j} salta a cabecear..."),
    ("desborde", "palomita", "{a} desborda, la manda al área y {j} se tira de palomita..."),
    ("desborde", "volea", "{a} gana la línea de fondo, centra y {j} la espera de volea..."),
    ("desborde", "chilena", "{a} la cuelga desde la banda y {j} se acomoda para la chilena..."),
    ("desborde", "empujada", "{a} se va por la banda, la cruza por el área y {j} aparece solo..."),
    ("filtrado", "contragolpe", "{a} mete un pase filtrado y {j} se escapa solo..."),
    ("filtrado", "vaselina", "{a} la pone a la espalda de la defensa y {j} encara al portero..."),
    ("filtrado", "cruzado", "Contragolpe: {a} lanza a {j}, que corre y encara..."),
    ("pared", "remate", "{j} toca con {a}, se la devuelve en pared y queda de frente al arco..."),
    ("pared", "rincon", "{a} y {j} tiran una pared en la frontal y {j} se perfila..."),
    ("cambio", "volea", "{a} cambia el frente de banda a banda y {j} la espera de volea..."),
    ("taco", "remate", "{a} la deja de taco y {j} queda solo frente al arco..."),
    ("raso", "empujada", "{a} llega al fondo, la cede atrás y {j} aparece en el área..."),
    ("lateral", "cabezazo", "{a} saca de banda largo al área y {j} se eleva..."),
    ("saque_largo", "vaselina", "{a} pega un pelotazo desde su arco, {j} la gana y ve al portero adelantado..."),
    ("dos_uno", "cruzado", "Dos contra uno: {a} aguanta, se la cede a {j} y este encara..."),
]
_GOL_SOLO: list[tuple] = [
    ("gambeta", "regate", "{j} encara: se saca uno, se saca dos y va por el portero..."),
    ("gambeta", "cruzado", "{j} gambetea a dos, entra al área y se acomoda..."),
    ("gambeta", "angulo", "{j} deja a dos en el camino, levanta la cabeza y apunta..."),
    ("carrera", "contragolpe", "{j} arranca desde mitad de cancha y nadie lo alcanza..."),
    ("robo", "cruzado", "{j} roba la pelota en la salida y se va derecho al arco..."),
    ("rebote", "empujada", "La pelota queda suelta en el área y {j} llega primero..."),
    ("zapatazo", "lejos", "{j} la ve picando en la frontal y toma vuelo..."),
    ("giro", "rincon", "{j} recibe de espaldas, gira sobre su marca y mira el arco..."),
    ("cano", "cruzado", "{j} le hace un caño al defensa y entra al área..."),
    ("sombrero", "cruzado", "{j} le hace un sombrero al defensa y se va derecho al arco..."),
    ("bicicleta", "angulo", "{j} amaga con una bicicleta, sale de su marca y apunta..."),
    ("ruleta", "rincon", "{j} pisa la pelota, gira en ruleta y mira el arco..."),
]
_GOL_CIERRE: list[str] = [
    "GOOOOOL! {j} no perdona para {eq}!",
    "GOOOOOL! {j} define con clase — {eq} enloquece!",
    "GOOOL de {eq}! {j} no podía fallar esa!",
]
_GOL_CIERRE_DE: dict = {            # además de los de arriba, los que solo sirven si la metió así
    "empujada": ["GOOOL! {j} la empuja en el segundo palo!"], "regate": ["GOOOL! {j} engana al portero — pura magia!"],
    "angulo": ["GOOOL! Golazo de {j}, la clava en el angulo para {eq}!"], "cruzado": ["GOOOOL! {j} define cruzado, lejos del portero!"],
    "lejos": ["GOOOL! Remate seco de {j}, la red se infla — {eq} celebra!"], "rincon": ["GOOOOL! {j} la manda al rincon, imposible para el portero!"],
    "vaselina": ["GOOOL! {j} picándola ante la salida del portero! Que atrevimiento!"], "chilena": ["GOOOOL! De chilena, {j}! De chilena!"],
    "escorpion": ["GOOOOL! ¡De escorpión, {j}! ¡De escorpión!", "GOOOL! {j} la mete con los talones, de espaldas al mundo!"],
    "rabona": ["GOOOOL! ¡Golazo de rabona de {j}!"], "trivela": ["GOOOL! {j} con tres dedos, la pelota dobló la esquina!"],
    "taconazo": ["GOOOL! ¡Con el tacón, {j}! El portero todavía la busca!"], "tijera": ["GOOOOL! ¡Tijera de {j}, acostado en el aire!"],
    "pecho": ["GOOOL! {j} la mete con el pecho!"],
    "cabezazo": ["GOOOL! {j} la clava de cabeza para {eq}!"], "volea": ["GOOOL! Volea de {j}, sin dejarla caer!"],
}


def _portero_de(ja: list, ctx: Any = None):
    """El que está bajo los tres palos, el mismo que ataja."""
    return _D.arquero(ctx, ja)[0] if ja else None


def _contar_gol(ev: dict, goleador, asistente, equipo, portero=None):
    """La jugada entera de un gol: cómo llegó la pelota y con qué la metió, según haya habido pase o no. Con su propio azar: contar el gol
    no puede cambiar lo que pasa después en el partido. Devuelve quién dio el pase (en el pelotazo, el portero)."""
    azar = random.Random(f"gol|{ev.get('minuto')}|{goleador.nombre_completo}|{ev['detalle']}|{getattr(asistente, 'nombre_completo', '')}")
    # el pelotazo es del portero y solo sale donde no había asistente: quitársela a uno de campo movería su nota (y los cambios)
    saque = [g for g in _GOL_CON_PASE if g[0] == "saque_largo"]
    if asistente is not None:
        jugadas = [g for g in _GOL_CON_PASE if g not in saque]
    else:
        jugadas = _GOL_SOLO + (saque if portero is not None and portero is not goleador else [])
    ev["como"], ev["clase"], frase = azar.choice(jugadas)
    if ev["como"] == "saque_largo":
        asistente = portero
    ev["previa"] = frase.format(j=goleador.nombre_completo, a=getattr(asistente, "nombre_completo", ""))
    cierre = azar.choice(_GOL_CIERRE + _GOL_CIERRE_DE.get(ev["clase"], []) * 2)
    ev["detalle"] = f"{ev['previa']} {cierre.format(j=goleador.nombre_completo, eq=equipo.nombre)}"
    return asistente


_FALLO: list[str] = [
    "Tiro de {j} por encima del travesano!",
    "Ocasion perdida de {j} — el balon se va a las gradas.",
    "{j} falla increiblemente solo ante el arco.",
    "El palo le dice NO a {j}!",
    # v4.0.0: más variedad
    "{j} le pega mordido y el balon se va desviado.",
    "{j} define con el arco a su merced... y la tira afuera!",
    "Remate de {j} que pasa rozando el poste.",
    "{j} se enreda con el balon en el momento del remate.",
    "{j} prueba de lejos, pero sin direccion.",
    "{j} la cruza y da en la red lateral: se cantó el gol.",
    "{j} le pega al aire y la pelota sigue de largo.",
    "El disparo de {j} choca en un compañero y se pierde.",
    "{j} tropieza con la pelota cuando ya la tenía.",
    "{j} la manda al techo de la red, por fuera: medio estadio gritó gol.",
]
# Balón parado: {c} = cobrador, {j} = quien remata
_LIBRE: list[str] = [
    "Tiro libre de {c}, por encima de la barrera...",
    "{c} acomoda la pelota, mira la barrera y le pega...",
    "Tiro libre para {c}, con rosca...",
]
_CORNER: list[str] = [
    "Córner de {c}, {j} salta y cabecea...",
    "{c} la cuelga desde la esquina y aparece {j}...",
    "Córner cerrado de {c}: {j} se anticipa de cabeza...",
]
_SUBE_PORTERO: list[str] = [      # en el descuento y perdiendo por uno
    "¡Sube hasta el portero! {c} la cuelga y {j} salta a cabecear...",
    "{j} deja el arco solo y corre al área: la pone {c}, salta el portero...",
    "Última bala: {c} la manda al área y aparece {j}, ¡el portero!...",
]
_CENTRO: list[str] = [
    "Tiro libre de {c} al área y {j} la busca de cabeza...",
    "{c} la cuelga de tiro libre, salta {j}...",
]
_ENVION: list[str] = [
    "{e} se agranda: ahora quiere otro.",
    "A {e} se le subió la moral hasta las cejas.",
    "{e} huele sangre y se viene encima.",
    "Los de {e} corren como recién desayunados.",
]
_TRIBUNA: list[str] = [
    "¡La tribuna empuja! {e} va con todo por la victoria.",
    "El estadio se cae: {e} no quiere el empate.",
    "Hasta el vendedor de empanadas grita: ¡{e} va por el triunfo!",
]
_DEFENSA: list[str] = [
    "{d} llega con todo y despeja el peligro.",
    "Gran intervencion de {d}, limpia y sin falta.",
    "{d} anticipa bien y corta la jugada.",
    "{d} saca la pelota en la linea — increible!",
    "{d} gana el duelo por arriba y aleja el balon.",
    "{d} pone el cuerpo y bloquea el remate.",
    "{d} la despeja de chilena.",
    "{d} se barre justo a tiempo y se la lleva limpia.",
]
# v2.3.6: frases por posición de quien defiende la jugada.
_DEFENSA_POR: list[str] = [
    "Tapada monumental del portero {d}!",
    "{d} vuela y la saca del angulo!",
    "Paradon de {d}, que achica y tapa el remate.",
    "{d} ataja seguro en dos tiempos.",
    "{d} la saca de puños y aleja el peligro.",
    "{d} la tapa con el pie a último momento.",
    "{d} la roza con las uñas y la manda junto al palo.",
    "¡Doble atajada de {d}!",
]
_DEFENSA_MED: list[str] = [
    "{d} recupera en el mediocampo y corta la jugada.",
    "{d} se cruza a tiempo y roba el balon.",
    "Gran lectura de {d}, que intercepta el pase.",
    "{d} pone el cuerpo y bloquea el remate.",
    "{d} se barre desde atrás y se la quita limpia.",
]
_DEFENSA_DEL: list[str] = [
    "{d} baja a ayudar y recupera el balon.",
    "{d} presiona arriba y corta la salida rival.",
    "Sacrificio de {d}, que retrocede y quita el balon.",
]
_FRASES_DEFENSA_POR_POSICION: dict = {
    "POR": _DEFENSA_POR, "DEF": _DEFENSA, "MED": _DEFENSA_MED, "DEL": _DEFENSA_DEL,
}


# El azar global escoge siempre entre las primeras de cada lista (así no cambia ningún resultado); las que
# se agregaron después solo las escoge el azar propio de la jugada.
_N_ATAQUE, _N_FALLO, _N_ATAJADA, _N_PALO = 13, 9, 6, 5
_N_DEFENSA: dict = {"POR": 4, "DEF": 5, "MED": 3, "DEL": 3}


def _frase_defensa(defensor, azar=None) -> str:
    """Frase de una jugada defendida acorde a la posición REAL de quien la defiende."""
    puesto = getattr(defensor, 'posicion', 'DEF')
    puesto = puesto if puesto in _FRASES_DEFENSA_POR_POSICION else 'DEF'
    frases = _FRASES_DEFENSA_POR_POSICION[puesto]
    frase = random.choice(frases[:_N_DEFENSA[puesto]])
    if azar is not None:
        frase = azar.choice(frases)
    return frase.format(d=defensor.nombre_completo)
# v4.0.0: frases de las incidencias nuevas ({j} = protagonista, {d} = portero/defensor).
_ATAJADA: list[str] = [
    "{j} remata con fuerza... y {d} vuela para sacarla!",
    "Atajadon de {d} ante el disparo de {j}!",
    "{d} achica rapido y le tapa el mano a mano a {j}.",
    "{j} busca el palo lejano, pero {d} esta atento.",
    "{d} saca una mano milagrosa al cabezazo de {j}!",
    "Seguridad total de {d}: bloca el remate de {j}.",
    "¡{d} saca de puños el remate de {j}!",
    "¡{d} tapa con el pie el disparo de {j}!",
    "{d} la roza con las uñas: el remate de {j} sale junto al palo.",
    "¡Doble atajada de {d}! Primero a {j} y luego en el rebote.",
    "¡{d} la saca a lo escorpión! {j} no lo puede creer.",
    "{d} la tapa con la cara y se levanta como si nada: {j} se agarra la cabeza.",
    "{d} la saca a una mano cuando {j} ya festejaba.",
]
_PALO: list[str] = [
    "Uyyy! {j} estrella el balon en el palo!",
    "El travesaño salva al rival: remate de {j} que se estrella arriba.",
    "{j} pega en el poste! Se salvo el arco!",
    "La pelota de {j} besa el palo y sale!",
    "Ocasion clarisima de {j}: palo y fuera!",
    "¡Doble palo de {j}! Pega en uno, cruza el arco y da en el otro.",
]
_AMARILLA: list[str] = [
    "Tarjeta amarilla para {j} por una entrada tardia.",
    "{j} ve la amarilla por protestar.",
    "Amarilla a {j}: corto un contragolpe con falta.",
    "El arbitro amonesta a {j} por un agarron.",
    "{j} se lleva la amarilla por perder tiempo.",
    "Entrada fuerte de {j}: amarilla.",
]
_DOBLE_AMARILLA: list[str] = [
    "Segunda amarilla para {j}: se va a la calle!",
    "{j} ve la segunda amarilla y deja a su equipo con uno menos!",
    "Doble amarilla a {j}. Expulsado!",
    "{j} vuelve a pegar y el arbitro no perdona: roja por doble amarilla.",
    "Error infantil de {j}: segunda amarilla y afuera.",
]
_ROJA: list[str] = [
    "ROJA DIRECTA para {j}! Planchazo terrible!",
    "{j} se va expulsado por una agresion!",
    "Roja a {j} por cortar una ocasion manifiesta de gol!",
    "El arbitro saca la roja sin dudar: {j} a la ducha!",
    "Entrada criminal de {j}: roja directa!",
]
_LESION: list[str] = [
    "{j} se tira al cesped con gestos de dolor... no puede seguir!",
    "Mala noticia: {j} se toca el muslo y pide el cambio.",
    "{j} cae mal tras un choque y sale lesionado.",
    "{j} se retuerce en el suelo: entran las asistencias.",
    "{j} siente un pinchazo en la rodilla. Se acabo su partido.",
]
_CAMBIO: list[str] = [
    "Cambio: entra {e} por {s}.",
    "Mueve el banquillo: {s} deja su lugar a {e}.",
    "Sale {s}, entra {e}.",
    "Aire fresco: {e} ingresa por {s}.",
    "{s} se va ovacionado; entra {e}.",
]
_PENAL_GOL: list[str] = [
    "PENAL! {j} lo cambia por gol con frialdad para {eq}!",
    "GOOOL de penal! {j} manda al portero a un lado y la pelota al otro!",
    "Penal convertido por {j}: fuerte y arriba!",
    "{j} no falla desde los once pasos — gol de {eq}!",
    "Penal a lo Panenka de {j}! Gol de {eq}!",
]
_PENAL_FALLO: list[str] = [
    "PENAL para {eq}... y {j} lo falla! Se va desviado!",
    "Penal atajado! El portero adivina el remate de {j}!",
    "{j} la manda por encima del travesaño desde el punto penal!",
    "{j} estrella el penal en el palo!",
    "Que nervios: {j} resbala y el penal se va lejos.",
]
_FALTA: list[str] = [
    "Falta peligrosa sobre {j} en la frontal del area.",
    "{j} es derribado cerca del area: tiro libre.",
    "Juego brusco: le hacen falta a {j} en la banda.",
    "El arbitro pita falta a favor de {j}.",
    "{j} provoca la falta con un regate endiablado.",
]

_SILENCIO: list[str] = [
    "El partido se acomoda...",
    "Fase de juego sin peligro.",
    "Los equipos se estudian en el mediocampo.",
    "Pelota jugada sin profundidad.",
    "Se enfrian los animos en la cancha.",
]


def _emitir_narrativa(
    minuto:          int,
    atacante:        Jugador,
    defensor:        Jugador,
    resultado:       str,
    equipo_atk:      Equipo,
    goles_l:         int,
    goles_v:         int,
    nombre_local:    str,
    nombre_visitante: str,
) -> None:
    pfx = f"  Min {_RJ.texto(minuto):>2}"
    nb  = random.choice(_ATAQUE[:_N_ATAQUE]).format(j=atacante.nombre_completo, a="un compañero")
    if resultado == "gol":
        gol_txt = random.choice(_GOL).format(
            j=atacante.nombre_completo, eq=equipo_atk.nombre
        )
        print(f"{pfx} | {nb}")
        print(f"         {gol_txt}")
        print(f"         [{nombre_local} {goles_l} - {goles_v} {nombre_visitante}]")
    elif resultado in ("tiro", "atajada"):
        print(f"{pfx} | {nb}")
        print(f"         " + random.choice(_FALLO[:_N_FALLO]).format(j=atacante.nombre_completo))
    else:
        print(f"{pfx} | " + _frase_defensa(defensor))


def _armar_ataque(plantilla: str, atacante, ja: list, azar, ctx=None) -> tuple:
    """(frase, quién da el pase) de cómo llegó una jugada que no fue gol; None si nadie se la pasa."""
    pasador = None
    if "{a}" in plantilla:
        if "desde su arco" in plantilla:
            pasador = _portero_de(ja, ctx)
        else:
            cands = [j for j in ja if j is not atacante and getattr(j, "posicion", "") in ("MED", "DEL")]
            cands = cands or [j for j in ja if j is not atacante and getattr(j, "posicion", "") != "POR"]
            pasador = azar.choice(cands) if cands else None
        if pasador is None or pasador is atacante:
            plantilla, pasador = _ATAQUE[0], None
    return plantilla.format(j=atacante.nombre_completo, a=getattr(pasador, "nombre_completo", "")), pasador


def _evento_jugada(minuto: int, resultado: str, eq_a, eq_d, atacante, defensor, portero, ja: list,
                   lado_a: str, ctx=None, jugada: str = "", quien_cobra=None, envion=None, lujo=None) -> dict:
    """
    v4.0.0: arma el evento de una jugada y lo aplica al ctx. Un 'gol' puede ser de penal (mismo
    gol, otra frase) y lleva asistente; `resultado` 'atajada' es del arquero; un 'tiro' puede ser
    'ocasion' (palo); la jugada defendida suma al defensor. `jugada` = '' | 'libre' | 'corner'.
    Los objetos van en el evento (ver partido_ctx).
    """
    if jugada == "libre":
        nb = random.choice(_LIBRE).format(c=atacante.nombre_completo)
    elif jugada in ("corner", "centro"):
        nb = random.choice(_CORNER if jugada == "corner" else _CENTRO).format(c=quien_cobra.nombre_completo, j=atacante.nombre_completo)
    else:
        nb = random.choice(_ATAQUE[:_N_ATAQUE])
    if jugada in ("corner", "centro") and getattr(atacante, "posicion", "") == "POR":
        nb = random.choice(_SUBE_PORTERO).format(c=quien_cobra.nombre_completo, j=atacante.nombre_completo)
    corto = jugada == "corner" and ctx is not None and _O.plan(eq_a, _estilo(ctx, lado_a, eq_a), ctx.planes.get(lado_a))["esquina"] == "corto"
    if corto:
        nb = f"Córner en corto de {quien_cobra.nombre_completo}, {atacante.nombre_completo} la espera y le pega..."
    ev = {"minuto": minuto, "tipo": resultado, "equipo_id": eq_a.id, "lado": lado_a,
          "jugador": atacante, "jugador_id": getattr(atacante, "id", None),
          "defensor": defensor, "defensor_id": getattr(defensor, "id", None),
          "portero": portero, "jugada": jugada, "cobrador": quien_cobra}
    lado_d = "v" if lado_a == "l" else "l"
    # el relato de lo que no es gol varía con su propio azar: no puede cambiar lo que pasa en el partido
    azar = random.Random(f"jugada|{minuto}|{resultado}|{atacante.nombre_completo}|{getattr(defensor, 'nombre_completo', '')}|{nb}")
    pasador = None
    if lujo is not None:
        nb = _F.frase(lujo, atacante)
        ev.update(lujo=_F.marca(lujo), como=lujo["t"]["arranque"])
        pasador = lujo["pasador"]
    elif not jugada:
        plantilla, nb = nb, None
    elif jugada in ("corner", "centro") and quien_cobra is not atacante:
        pasador = quien_cobra
    if lujo is not None and not lujo["sale"]:
        tipo, final = _F.fallo(lujo, atacante, defensor)
        if tipo == "defensa":
            ev.update(tipo=tipo, jugador=defensor, jugador_id=getattr(defensor, "id", None), atacante=atacante, equipo_id=eq_d.id, lado=lado_d)
        else:
            ev["tipo"] = tipo
        ev["detalle"] = f"{nb} {final}"
    elif resultado == "gol":
        amb = ctx.ambiente if ctx is not None else None
        ev["penal"] = not jugada and lujo is None and random.random() < PROB_PENAL_GOL * (amb.penales[lado_a] if amb else 1.0)
        frases = _PENAL_GOL if ev["penal"] else _GOL
        ev["detalle"] = random.choice(frases).format(j=atacante.nombre_completo, eq=eq_a.nombre)
        if jugada:
            if corto:
                ev["clase"] = "volea"                               # en corto se remata con el pie
            remate = _GOL_CIERRE + (_GOL_CIERRE_DE["volea" if corto else "cabezazo"] * 2 if jugada != "libre" else [])     # el cierre dice lo mismo que el dibujo
            ev["detalle"] = f"{nb} {azar.choice(remate).format(j=atacante.nombre_completo, eq=eq_a.nombre)}"
            ev["previa"] = nb
        asistente = pasador = None
        if jugada in ("corner", "centro"):
            asistente = quien_cobra if quien_cobra is not atacante else None
        elif lujo is not None:
            asistente = lujo["pasador"]
            if asistente is None and random.random() < 0.6:          # se la dieron antes de inventar
                cands = [j for j in ja if j is not atacante and getattr(j, "posicion", "") in ("MED", "DEL")]
                asistente = random.choice(cands) if cands else None
        elif not jugada and not ev["penal"] and random.random() < 0.7:
            cands = [j for j in ja if j is not atacante and getattr(j, "posicion", "") in ("MED", "DEL")]
            cands = cands or [j for j in ja if j is not atacante and getattr(j, "posicion", "") != "POR"]
            asistente = random.choice(cands) if cands else None
        ev["asistente"] = asistente
        ev["asistente_id"] = getattr(asistente, "id", None)
        if lujo is not None:
            ev["clase"], ev["previa"] = azar.choice(lujo["t"]["clases"]), nb
            cierre = azar.choice(_GOL_CIERRE + _GOL_CIERRE_DE.get(ev["clase"], []) * 2)
            ev["detalle"] = f"{nb} {cierre.format(j=atacante.nombre_completo, eq=eq_a.nombre)}"
        elif not jugada and not ev["penal"]:
            asistente = _contar_gol(ev, atacante, asistente, eq_a, _portero_de(ja, ctx))
            ev["asistente"], ev["asistente_id"] = asistente, getattr(asistente, "id", None)
        if asistente is not None:
            ev["detalle"] += f" (asist. {getattr(asistente, 'apellido', '')})"
        if envion is not None:
            ev["envion"] = envion
    elif resultado == "atajada":
        ev.update(jugador=portero, jugador_id=getattr(portero, "id", None),
                  atacante=atacante, equipo_id=eq_d.id, lado=lado_d)
        random.choice(_ATAJADA[:_N_ATAJADA])
        ev["detalle"] = azar.choice(_ATAJADA).format(j=atacante.nombre_completo, d=portero.nombre_completo)
        if jugada or lujo is not None:
            ev["detalle"] = f"{nb} {ev['detalle']}"
    elif resultado == "tiro":
        if random.random() < PROB_PALO:
            ev["tipo"] = "ocasion"
            random.choice(_PALO[:_N_PALO])
            ev["detalle"] = azar.choice(_PALO).format(j=atacante.nombre_completo)
            if jugada or lujo is not None:
                ev["detalle"] = f"{nb} {ev['detalle']}"
        else:
            random.choice(_FALLO[:_N_FALLO])
            if nb is None:
                nb, pasador = _armar_ataque(azar.choice(_ATAQUE), atacante, ja, azar, ctx)
            ev["detalle"] = f"{nb} {azar.choice(_FALLO).format(j=atacante.nombre_completo)}"
    else:
        ev.update(tipo="defensa", jugador=defensor, jugador_id=getattr(defensor, "id", None),
                  atacante=atacante, equipo_id=eq_d.id, lado=lado_d)
        if nb is None:
            nb, pasador = _armar_ataque(azar.choice(_ATAQUE), atacante, ja, azar, ctx)
        ev["detalle"] = f"{nb} " + _frase_defensa(defensor, azar)
    if pasador is not None:
        ev["pasador"] = pasador
    if ctx is not None:
        _aplicar_evento(ctx, ev)
    return ev


def _patada(ctx, eventos: list, minuto: int, lado: str, equipo, quien, victima, lujo: dict) -> None:
    """Al burlado no le gustó el lujo: amarilla (y roja si ya tenía una)."""
    if getattr(quien, "posicion", "") == "POR" or _clave(quien) in ctx.fuera:
        return
    base = {"minuto": minuto, "equipo_id": equipo.id, "lado": lado, "jugador": quien, "jugador_id": quien.id}
    _emitir(ctx, eventos, {**base, "tipo": "amarilla", "detalle": random.choice(_F.PATADA).format(
        j=quien.nombre_completo, a=victima.nombre_completo, t=lujo["t"]["nombre"])})
    if ctx.amarillas.get(_clave(quien), 0) >= 2:
        _emitir(ctx, eventos, {**base, "tipo": "roja", "motivo": "doble amarilla", "partidos": 1,
                               "detalle": random.choice(_DOBLE_AMARILLA).format(j=quien.nombre_completo)})


def _contar_carril(ev: dict, carril: int, tac: Optional[dict]) -> None:
    """Anota por dónde fue la jugada (visto por el que ataca) y, si fue cosa de la pizarra, lo cuenta."""
    ev["carril"] = carril
    if tac is None:
        return
    if tac["robo"] and random.random() < tac["robo"]:
        ev["robo"] = True
        ev["detalle"] = f"¡Robo arriba! {ev['detalle']}"
    elif carril and carril == tac["ataque"]:
        ev["detalle"] = f"Por {_C.NOMBRE[carril]}: {ev['detalle']}"


def _rend(ctx, j, en_cancha: int) -> float:
    """Rendimiento en el puesto que ocupa. Con menos de 11, quien tapa otra línea no paga además:
    ese hueco ya lo cobra mult_bajas."""
    puesto = ctx.puestos.get(_clave(j), "")
    if en_cancha < 11 and puesto in _P.PUESTOS and _P.PUESTOS[puesto][1] != getattr(j, "posicion", "MED"):
        return 1.0
    return _P.rendimiento(j, puesto)


def _estilo(ctx, lado: str, equipo) -> str:
    """El estilo con el que juega HOY (la IA puede cambiarlo en el descanso)."""
    return (ctx.estilos.get(lado) if ctx is not None else None) or getattr(equipo, "estilo_dt", "") or ""


def _bono_cancha(ctx, lado: str, equipo) -> float:
    """Factor de los puestos clave del estilo con los que están en cancha (igual visto y simulado)."""
    llave = (lado, _estilo(ctx, lado, equipo))
    valor = ctx.bonos.get(llave)
    if valor is None:
        once = ctx.en_cancha[lado]
        valor = ctx.bonos[llave] = 1.0 + _P.bono_clave(llave[1], once, [ctx.puestos.get(_clave(j), "") for j in once])
    return valor


def _tactica(ctx, lado: str, eq_a, eq_d) -> Optional[dict]:
    """
    Lo que las órdenes le cambian al ataque de `lado` (ver ordenes.py): ocasiones, calidad, a quién marcan y quién
    lo marca. None si nadie se salió del plan de su estilo (todos los partidos entre clubes de la IA). Se guarda
    en ctx.bonos, que se vacía al cambiar la cancha, el estilo o el plan.
    """
    if ctx is None or not (ctx.planes or getattr(eq_a, "ordenes", None) or getattr(eq_d, "ordenes", None)):
        return None
    llave = ("ordenes", lado)
    if llave not in ctx.bonos:
        otro = "v" if lado == "l" else "l"
        ea, ed = _estilo(ctx, lado, eq_a), _estilo(ctx, otro, eq_d)
        pa, pd = _O.plan(eq_a, ea, ctx.planes.get(lado)), _O.plan(eq_d, ed, ctx.planes.get(otro))
        ja, jd = ctx.en_cancha[lado], ctx.en_cancha[otro]
        oc, ca = _O.ventajas(eq_a, pa, ea, ja, eq_d, pd, ed, jd, ctx.puestos, ctx.puestos)
        victima = _O.marcado(pd, ja)
        mio = _O.perro(ja) if _O.marcado(pa, jd) is not None else None

        def peso(j):
            return (_O.peso_ataque(j, pa) * (_O.MARCA_PIDE if j is victima else 1.0)
                    * (_O.MARCADOR_PIDE if j is mio else 1.0) * _C.sesgo(pa, ctx.puestos.get(_clave(j), "")))
        ctx.bonos[llave] = {"ocasiones": 1.0 + oc, "calidad": 1.0 + ca, "plan": pa, "victima": victima, "peso": peso,
                            "perro": _O.perro(jd) if victima is not None else None,
                            "tarjetas": _O.tarjetas(pd, ed),
                            "ataque": pa["ataque"], "robo": _C.robo(pa, pd) / max(0.5, 1.0 + oc)}
    return ctx.bonos[llave]


def procesar_minuto(
    minuto:    int,
    local:     Equipo,
    visitante: Equipo,
    jug_l:     list,
    jug_v:     list,
    goles_l:   int,
    goles_v:   int,
    narrativa: bool,
    atk_l:     float = 1.0,
    def_l:     float = 1.0,
    atk_v:     float = 1.0,
    def_v:     float = 1.0,
    eventos_acumulados: Optional[list] = None,
    suerte_l:  float = 0.0,
    suerte_v:  float = 0.0,
    ment_l:    str = "normal",
    ment_v:    str = "normal",
    probs:     Optional[tuple] = None,
    ctx:       Any = None,
) -> tuple[int, int]:
    """
    Simula un minuto de partido.
    Ambos equipos pueden generar una oportunidad en el mismo minuto.
    v2.5.0: `ment_l`/`ment_v` = mentalidad ya resuelta de cada lado (ver EFECTO_MENTALIDAD).
    v4.0.0: con `ctx` (partido_ctx.EstadoPartido) juegan los que están en cancha; cada jugador
    que falte (expulsado / lesionado sin cambio) resta según su línea; cada evento se aplica al ctx.
    Retorna (goles_local, goles_visitante) actualizados.
    """
    # v3.7.0: `probs` precalculadas por tramo (la posesión no cambia minuto a minuto; con
    # 16 ligas recalcularla 90 veces por partido era la mitad del tiempo de una jornada).
    prob_l, prob_v = probs if probs else (
        _probs_ataque(local, visitante, ctx.en_cancha['l'], ctx.en_cancha['v']) if ctx is not None
        else _probs_ataque(local, visitante, jug_l, jug_v))
    silencio = True
    ef_l = _efecto_mentalidad(ment_l, minuto, goles_l - goles_v)
    ef_v = _efecto_mentalidad(ment_v, minuto, goles_v - goles_l)

    for es_local, eq_a, eq_d, prob, ma, md, ja, jd, suerte, ef_a in (
        (True,  local,    visitante, prob_l * ef_l["prob"], atk_l * ef_l["atk"], def_v * ef_v["def"],
         jug_l, jug_v, suerte_l - suerte_v * 0.5, ef_l),
        (False, visitante, local,   prob_v * ef_v["prob"], atk_v * ef_v["atk"], def_l * ef_l["def"],
         jug_v, jug_l, suerte_v - suerte_l * 0.5, ef_v),
    ):
        lado_a, lado_d = ('l', 'v') if es_local else ('v', 'l')
        amb = ctx.ambiente if ctx is not None else None
        k_tecnica = 1.0
        if amb is not None:
            ma *= amb.ataque
            if minuto > _MINUTO_AHOGO:
                ma *= amb.ahogo[lado_a]
            k_tecnica = amb.k_tecnica
        if ctx is not None:   # v4.0.0
            ja, jd = ctx.en_cancha[lado_a], ctx.en_cancha[lado_d]
            if not ja or not jd:
                continue
            ma *= _bono_cancha(ctx, lado_a, eq_a) * ctx.peligro.get(lado_a, 1.0)
            if amb is not None:
                ma *= amb.rinde[lado_a]
            for lado_e, tipo_e, factor, ultimo in ctx.efectos:   # incidentes que siguen vigentes
                if minuto <= ultimo:
                    if tipo_e == 'ataque' and lado_e == lado_a:
                        ma *= factor
                    elif tipo_e == 'defensa' and lado_e == lado_d:
                        md *= factor
            if lado_a in ctx.envion and minuto <= ctx.envion[lado_a][1]:
                ma *= ctx.envion[lado_a][0]
            # v4.6.0: cada baja pesa según la línea que deja con hueco (ver mult_bajas).
            if len(ja) < 11:
                form_a = getattr(getattr(eq_a, "alineacion_activa", None), "formacion", None) or formacion_de(eq_a)
                p_a, a_a, _ = _mult_bajas(ja, form_a)
                prob *= p_a
                ma *= a_a
            if len(jd) < 11:
                form_d = getattr(getattr(eq_d, "alineacion_activa", None), "formacion", None) or formacion_de(eq_d)
                md *= _mult_bajas(jd, form_d)[2]
        if _RJ.real(minuto) > (120 if _RJ.en_prorroga(minuto) else 90):   # v4.4.0: en la adición todos van al ataque
            prob *= BONO_GOL_ADICION
        # v2.3.6: con 3+ goles de ventaja el que gana levanta el pie (goleadas de 7 raras).
        ventaja = (goles_l - goles_v) if es_local else (goles_v - goles_l)
        if ventaja >= 3:
            prob *= FRENO_GOLEADA ** (ventaja - 2)
        tac = _tactica(ctx, lado_a, eq_a, eq_d)
        if tac is not None:
            prob *= tac["ocasiones"]
            ma *= tac["calidad"]
        plan_a = tac["plan"] if tac is not None else _SIN_PLAN
        if random.random() > prob:
            continue
        silencio  = False
        # Quién ataca, quién marca y quién ataja (duelos.py). El % de ataques de defensas depende de
        # la mentalidad; en TODO O NADA ataca cualquiera de los 10 de campo.
        por, de_verdad = _D.arquero(ctx, jd)
        gusto = _D.inclinacion(ctx, lado_d, jd)
        azar = random.random()
        jugada = "libre" if azar < _D.PROB_LIBRE else "corner" if azar < _D.PROB_LIBRE + _D.PROB_CORNER else ""
        quien_cobra = None
        if jugada == "libre" and plan_a["libre"] == "centrado":
            jugada = "centro"
            quien_cobra = _D.cobrador(eq_a, ja, "cobra_libres")
            atacante = _D.cabeceador(ctx, ja, quien_cobra, bool(plan_a["suben"]))
            defensor = _D.marca_de_zona(ctx, jd, "centro", por)
        elif jugada == "libre":
            quien_cobra = atacante = _D.cobrador(eq_a, ja, "cobra_libres")
            defensor = _D.marca_de_zona(ctx, jd, "centro", por)
        elif jugada == "corner":
            quien_cobra = _D.cobrador(eq_a, ja, "cobra_corners")
            corto = plan_a["esquina"] == "corto"
            atacante = (_D.elegir_atacante(ctx, lado_a, [j for j in ja if j is not quien_cobra] or ja, 0.0, gusto,
                                           tac["peso"] if tac else None) if corto
                        else _D.cabeceador(ctx, ja, quien_cobra, bool(plan_a["suben"])))
            defensor = _D.marca_de_zona(ctx, jd, "centro", por)
        else:
            atacante = _D.elegir_atacante(ctx, lado_a, ja, ef_a["def_goleador"], gusto,
                                           tac["peso"] if tac else None)
            defensor, _zona = _D.elegir_marca(ctx, jd, _D.puesto(ctx, atacante), gusto, por)
            if tac is not None and atacante is tac["victima"] and tac["perro"] is not None:
                ma *= _O.MARCA_RINDE         # el perro de presa no lo suelta
                defensor = tac["perro"]
        lujo = _F.intenta(ctx, atacante, ja) if not jugada else None
        sube = None
        if not (jugada == "corner" and plan_a["esquina"] == "corto"):
            sube = _D.portero_que_sube(ctx, ja, jugada, _RJ.real(minuto) > (120 if _RJ.en_prorroga(minuto) else 90), ventaja)
            if sube is quien_cobra:
                sube = None
            atacante = sube or atacante
        # Fuera de puesto se aporta menos (1.0 si está en el suyo)
        r_a = r_d = 1.0
        if ctx is not None:
            r_a = _rend(ctx, atacante, len(ja))
            r_d = _rend(ctx, defensor, len(jd))
            ma *= _factor_capitan(ctx, lado_a, atacante)
            md *= _factor_capitan(ctx, lado_d, defensor)
        if lujo is not None and lujo["sale"]:
            ma *= _F.BONO
        if lujo is not None and not lujo["sale"]:
            resultado, remate = "defensa", 0.0
        elif jugada == "libre":   # directo: la técnica del cobrador contra el arquero
            precision = _D.PROB_LIBRE_PUERTA + _D.PESO_LIBRE * (atacante.tecnica - 80)
            resultado = "puerta" if random.random() < precision * ma else "tiro"
            remate = atacante.tecnica
        else:
            if jugada and not (jugada == "corner" and plan_a["esquina"] == "corto"):
                primero = jugada == "corner" and plan_a["esquina"] == "primero"      # manda el pie, no la altura
                poder = (_D.poder_cabeza(atacante, ma * r_a) - (2.0 if primero else 0.0)
                         + (_D.VENTAJA_PORTERO if sube is not None else 0.0)
                         + _D.PESO_CENTRO * (2.0 if primero else 1.0) * (quien_cobra.tecnica - 80))
            else:
                poder = atacante.poder_ataque_efectivo(ma * r_a)
            resultado = resolver_choque(
                poder,
                defensor.poder_defensa_efectivo(md * r_d),
                _estilo(ctx, lado_a, eq_a),
                _estilo(ctx, lado_d, eq_d),
                suerte,
                k_tecnica,
            )
            remate = atacante.poder_ataque_efectivo(r_a) / 1.8 if sube is None else _D.REMATE_PORTERO
        envion = None
        if resultado == "puerta":
            extra = amb.gol_extra if amb is not None else 0.0
            resultado = "gol" if random.random() < _D.prob_gol(remate, por, de_verdad) + extra else "atajada"
        if resultado == "gol":
            if es_local: goles_l += 1
            else:        goles_v += 1
            if es_local and minuto >= ENVION_TRIBUNA_DESDE and goles_l == goles_v:
                envion = (ENVION_TRIBUNA, 999)
            else:
                envion = (ENVION_FACTOR, minuto + ENVION_MINUTOS)

        # Generar detalles del evento para match_screen.py
        try:
            if eventos_acumulados is not None:
                ev = _evento_jugada(minuto, resultado, eq_a, eq_d, atacante, defensor, por,
                                    ja, lado_a, ctx, jugada, quien_cobra, envion, lujo)
                if not jugada and ctx is not None:
                    _contar_carril(ev, _C.lado_de(ctx.puestos.get(_clave(atacante), "")), tac)
                eventos_acumulados.append(ev)
                if lujo is not None and lujo["sale"] and resultado != "gol" and not lujo["t"]["pase"] and random.random() < _F.PROB_PATADA:
                    _patada(ctx, eventos_acumulados, minuto, lado_d, eq_d, defensor, atacante, lujo)
                # el relato del envión: siempre si empuja la tribuna; si no, de vez en cuando
                if envion and (envion[0] == ENVION_TRIBUNA or random.random() < PROB_FRASE_ENVION):
                    frases = _TRIBUNA if envion[0] == ENVION_TRIBUNA else _ENVION
                    eventos_acumulados.append({"minuto": minuto, "tipo": "envion", "lado": lado_a,
                                               "equipo_id": eq_a.id,
                                               "detalle": random.choice(frases).format(e=eq_a.nombre)})
        except Exception as e_ev:
            logger.debug(f"procesar_minuto: no se pudo narrar la jugada: {e_ev}")

        if narrativa:
            _emitir_narrativa(
                minuto, atacante, defensor, resultado, eq_a,
                goles_l, goles_v, local.nombre, visitante.nombre,
            )

    if narrativa and silencio and minuto % 10 == 0:
        print(f"  Min {_RJ.texto(minuto):>2} | {random.choice(_SILENCIO)}")

    return goles_l, goles_v


def simular_partido(
    local:       Equipo,
    visitante:   Equipo,
    narrativa:   bool = False,
    decision_mt: Optional[dict] = None,
    con_eventos_caoticos: bool = False,
    *args,
    ment_l: str = "ia",
    ment_v: str = "ia",
    aplicar_fisico: bool = True,
    ctx: Any = None,
    auto_l: bool = True,
    auto_v: bool = True,
    si_empata: Any = None,            # (gl, gv) -> bool: con ese marcador, ¿se juega la prórroga?
    factor_tarjetas: float = 1.0,     # v0.4.23.0: tono agresivo en la prensa (se copia al ctx que se crea aquí)
    ambiente: Any = None,             # ambiente.Ambiente: árbitro y clima del partido del user
    **kwargs
) -> Resultado:
    """
    Simula 90 minutos completos (más 3-10 de adición, v4.4.0) entre dos equipos.
    v2.5.0: `ment_l`/`ment_v` = mentalidad fija de cada lado o "ia" (la decide la IA).

    decision_mt puede contener claves 'atk_l', 'def_l', 'atk_v', 'def_v'
    como multiplicadores de la 2a mitad (decision de medio tiempo del jugador).
    """
    gl, gv = 0, 0
    # v3.1.0: el cierre físico cuenta minutos por id. v4.0.0: siempre (desarrollo y UI usan ids).
    from alpha_football.models import asegurar_ids_unicos
    asegurar_ids_unicos(local)
    asegurar_ids_unicos(visitante)
    # v0.8.1: solo los 11 titulares pueden participar (evita goles del banco).
    jl = _once_titular(local)
    jv = _once_titular(visitante)
    # v0.8.5: guard — si una plantilla queda vacía (datos corruptos / equipo sin jugadores),
    # devolvemos un marcador por defecto en vez de reventar con "list index out of range".
    # Tras el fix de copa los equipos siempre traen plantilla; esto es defensa en profundidad.
    if not jl or not jv:
        return Resultado(local.nombre, visitante.nombre, 0, 0, eventos=[])
    mt = decision_mt or {}
    eventos_partido = []
    if ctx is None:   # v4.0.0: estado vivo del partido (tarjetas, lesiones, cambios, notas)
        from alpha_football.partido_ctx import nuevo_estado
        ctx = nuevo_estado(local, visitante, jl, jv, auto_l, auto_v)
    if factor_tarjetas != 1.0:
        ctx.factor_tarjetas = factor_tarjetas
    if ambiente is not None:
        ctx.ambiente = ambiente
        if ambiente.arbitro:
            eventos_partido.append(ambiente.evento())
    # v0.7: sinergia formación/táctica/familiaridad sobre el ataque de cada equipo.
    syn_l = synergy_equipo(local, con_clave=False)
    syn_v = synergy_equipo(visitante, con_clave=False)
    brecha = _media(jl) - _media(jv)
    poseidos: list = []
    suerte_l, suerte_v = sortear_suerte(local, visitante, brecha=brecha, poseidos=poseidos)

    d = brecha if "ia" in (ment_l, ment_v) else 0.0
    previas: dict = {}
    # v4.4.0: minutos de adición (el árbitro puede acortarla o alargarla)
    ctx.fin = 90 + (ctx.ambiente.adicion() if ctx.ambiente is not None else random.randint(*ADICION))
    for mitad in (1, 2):
        # los descuentos de la 1ª mitad ya están en ctx.fin cuando se arma la 2ª
        minutos = range(1, 46) if mitad == 1 else range(46, ctx.fin + 1)
        al = (mt.get("atk_l", 1.0) if mitad == 2 else 1.0) * syn_l
        dl = mt.get("def_l", 1.0) if mitad == 2 else 1.0
        av = (mt.get("atk_v", 1.0) if mitad == 2 else 1.0) * syn_v
        dv = mt.get("def_v", 1.0) if mitad == 2 else 1.0
        gl, gv = _simular_minutos(local, visitante, jl, jv, minutos, gl, gv, narrativa,
                                  al, dl, av, dv, eventos_partido, suerte_l + PESO_MEDIA * brecha,
                                  suerte_v - PESO_MEDIA * brecha,
                                  ment_l, ment_v, d, previas, ctx=ctx)

    if si_empata is not None and si_empata(gl, gv):
        ctx.a_la_prorroga()
        gl, gv = _simular_minutos(local, visitante, jl, jv, range(_RJ.INICIO + 1, ctx.fin + 1), gl, gv, narrativa,
                                  al, dl, av, dv, eventos_partido, suerte_l + PESO_MEDIA * brecha,
                                  suerte_v - PESO_MEDIA * brecha, ment_l, ment_v, d, previas, ctx=ctx)

    for lado in poseidos:
        eventos_partido.append(evento_poseidos(lado, local if lado == 'l' else visitante))
        eventos_partido.sort(key=lambda ev: ev.get("minuto", 0))
    for j in ctx.jugadores.values():
        j.energia_vivo = None
    from alpha_football.partido_ctx import notas_finales, minutos_por_id, incidencias_de
    if aplicar_fisico:   # v3.1.0: partidos de la IA (el user cierra su parte en vestuario)
        from alpha_football.energia import cerrar_partido
        cerrar_partido(local, minutos_por_id(ctx, 'l'), incidencias=incidencias_de(ctx, 'l', local))
        cerrar_partido(visitante, minutos_por_id(ctx, 'v'), incidencias=incidencias_de(ctx, 'v', visitante))
    return Resultado(local.nombre, visitante.nombre, gl, gv, eventos=eventos_partido,
                     ctx=ctx, notas=notas_finales(ctx, gl, gv))


def suplentes_disponibles(ctx, lado: str, equipo) -> list:
    """
    v4.0.0: quiénes pueden entrar: de la plantilla, fuera de cancha, que no hayan jugado ya este
    partido, sin lesión ni sanción. Si el equipo tiene convocados (banco del user), solo esos.
    """
    from alpha_football.partido_ctx import clave
    jugadores = list(getattr(equipo, "jugadores", []) or [])
    alin = getattr(equipo, "alineacion_activa", None)
    convocados = list(getattr(alin, "convocados", []) or []) if alin is not None else []
    base = [jugadores[i] for i in convocados if 0 <= i < len(jugadores)] if convocados else jugadores
    return [j for j in base
            if clave(j) not in ctx.entrada
            and getattr(j, "lesion_dias", 0) == 0 and not _sancionado(j)]


def elegir_cambio_ia(ctx, lado: str, equipo, minuto: int, sale=None) -> Optional[tuple]:
    """
    v4.0.0: (sale, entra) de un cambio de la IA. Sale el de campo más cansado (desempate: peor
    nota en vivo) o `sale` si ya viene dado; entra el mejor suplente de su puesto (o el mejor).
    """
    from alpha_football.energia import UMBRAL_AMARILLO
    from alpha_football.partido_ctx import clave, nota_en_vivo
    if sale is None:
        campo = [j for j in ctx.en_cancha[lado] if getattr(j, "posicion", "") != "POR"]
        if not campo:
            return None
        mult = gasto_de_lado(ctx, lado, equipo)
        sale = min(campo, key=lambda j: (energia_viva(ctx, lado, equipo, j, minuto, mult), nota_en_vivo(ctx, clave(j))))
    sups = suplentes_disponibles(ctx, lado, equipo)
    if not sups:
        return None
    puesto = ctx.puestos.get(_clave(sale)) or _P.puesto_de(sale)
    aptos = [j for j in sups if (getattr(j, "posicion", "") == "POR") == (puesto == "POR")]
    if not aptos:   # último recurso, y solo para tapar a un lesionado
        if _clave(sale) not in ctx.fuera:
            return None
        aptos = sups
    return sale, max(aptos, key=lambda j: getattr(j, "overall", 0) * _P.rendimiento(j, puesto) 
               * min(1.0, float(getattr(j, "energia", 100.0)) / UMBRAL_AMARILLO))


def evento_cambio(minuto: int, lado: str, equipo, sale, entra, ya_fuera: bool = False, extra: bool = False) -> dict:
    """v4.0.0: evento 'cambio' (entra por sale). `ya_fuera` = el que sale ya dejó la cancha (lesión). `extra` = el que
    se da por una lesión cuando ya no quedan cambios."""
    return {"minuto": minuto, "tipo": "cambio", "equipo_id": getattr(equipo, "id", None), "lado": lado,
            "jugador": entra, "jugador_id": getattr(entra, "id", None), "entra": entra,
            "sale": None if ya_fuera else sale, "sale_id": getattr(sale, "id", None), "sale_obj": sale, "extra": extra,
            "detalle": ("Cambio extra por lesión. " if extra else "") + random.choice(_CAMBIO).format(e=entra.nombre_completo, s=sale.nombre_completo)}


_FACTOR_LESION_MAX: float = 3.0   # energia.factor_lesion(0) con UMBRAL 60 (cota para el sorteo)
# v4.0.0: un solo sorteo por equipo y minuto; cada incidencia ocupa su tramo de [0, 1).
_C_AMARILLA = PROB_AMARILLA_MIN
_C_ROJA = _C_AMARILLA + PROB_ROJA_MIN
_C_LESION = _C_ROJA + PROB_LESION_90 / 90 * 11 * _FACTOR_LESION_MAX
_C_PENAL = _C_LESION + PROB_PENAL_FALLADO
_C_FALTA = _C_PENAL + PROB_FALTA_MIN


def _remapear_sorteo_tarjetas(r: float, k: float) -> float:
    """v0.4.23.0: tono agresivo en la prensa. Ensancha solo el tramo de tarjetas [0, _C_ROJA) por `k`; el resto
    del sorteo (lesiones, penales, faltas) conserva su masa. k = 1 es la identidad y el mapa es monótono."""
    return r / k if r < k * _C_ROJA else r - (k - 1.0) * _C_ROJA


def _emitir(ctx, eventos: list, ev: dict) -> None:
    eventos.append(ev)
    _aplicar_evento(ctx, ev)
    if ev["tipo"] == "cambio":   # el que entra juega con su energía de hoy
        ev["entra"].energia_vivo = float(getattr(ev["entra"], "energia", 100.0))


def _relevo_lesion(ctx, eventos: list, lado: str, eq, m: int, j) -> None:
    """Cambio de la IA por un lesionado (el del user lo elige él)."""
    if ctx.auto_cambios.get(lado) and ctx.puede_relevar(lado):
        par = elegir_cambio_ia(ctx, lado, eq, m, sale=j)
        if par:
            extra = ctx.cambios.get(lado, 0) >= ctx.tope(lado)
            _emitir(ctx, eventos, evento_cambio(m, lado, eq, par[0], par[1], ya_fuera=True, extra=extra))


_MIN_EN_CANCHA = 8


def _incidente_minuto(m: int, local, visitante, ctx, eventos: list) -> None:
    """
    La situación del minuto (incidentes_partido.py): deja decididos aquí el equipo, los objetivos y
    el azar, para que quien aplique los mismos eventos llegue al mismo estado.
    """
    inc = _inc.sortear(min(90, _RJ.real(m)) if _RJ.en_prorroga(m) else m, random, ctx.incidentes_usados)
    if inc is None:
        return
    propio = "l" if inc["casa"] or random.random() < 0.5 else "v"
    rival = "v" if propio == "l" else "l"
    equipos = {"l": local, "v": visitante}
    campo = {l: [j for j in ctx.en_cancha[l] if getattr(j, "posicion", "") != "POR"] or ctx.en_cancha[l]
             for l in ("l", "v")}
    if not campo["l"] or not campo["v"]:
        return
    protagonista = random.choice(campo[propio])
    lados = {_inc.P: (propio,), _inc.R: (rival,), _inc.A: (propio, rival)}
    efectos, aplicados, sueltos = [], [], []     # sueltos: tarjetas y lesiones (eventos normales)
    for ef in inc["efectos"]:
        tipo = ef["tipo"]
        if tipo == "descuento":
            n = min(ef["minutos"], _RJ.fin_reglamentario(ctx.fin) + _MAX_ADICION - ctx.fin)
            if n <= 0:
                continue
            efectos.append({"tipo": tipo, "minutos": n})
            aplicados.append({**ef, "minutos": n})
            continue
        if tipo in ("amarilla", "roja", "lesion"):
            lado = lados[ef["lado"]][0]
            j = protagonista if lado == propio else random.choice(campo[lado])
            expulsa = tipo != "amarilla" or ctx.amarillas.get(_clave(j), 0) >= 1
            if expulsa and len(ctx.en_cancha[lado]) <= _MIN_EN_CANCHA:
                continue
            sueltos.append((tipo, lado, j, ef))
        else:
            for lado in lados[ef["lado"]]:
                d = {**ef, "lado": lado}
                if tipo in ("energia", "moral"):
                    if ef["a"] == "uno":
                        d["objetivos"] = [protagonista if lado == propio else random.choice(campo[lado])]
                    else:
                        d["objetivos"] = list(ctx.en_cancha[lado])
                efectos.append(d)
        aplicados.append(ef)
    nombre = protagonista.nombre_completo
    datos = {"club": equipos[propio].nombre, "rival": equipos[rival].nombre}
    ev = {"tipo": "incidente", "minuto": m, "lado": propio, "equipo_id": ctx.ids_equipo.get(propio),
          "jugador": protagonista, "jugador_id": getattr(protagonista, "id", None), "incidente": inc["id"],
          "detalle": inc["texto"].format(j=nombre, **datos),
          "consecuencia": _inc.consecuencia({**inc, "efectos": aplicados}, datos["club"], datos["rival"], nombre),
          "efectos": efectos}
    _emitir(ctx, eventos, ev)
    for d in efectos:   # el cansancio se nota desde ya
        if d["tipo"] == "energia":
            for j in d["objetivos"]:
                actual = j.energia if j.energia_vivo is None else j.energia_vivo
                j.energia_vivo = max(0.0, min(100.0, float(actual) + d["valor"]))
    for tipo, lado, j, ef in sueltos:
        base = {"minuto": m, "equipo_id": ctx.ids_equipo.get(lado), "lado": lado, "jugador": j,
                "jugador_id": j.id}
        if tipo == "amarilla":
            _emitir(ctx, eventos, {**base, "tipo": tipo,
                                   "detalle": random.choice(_AMARILLA).format(j=j.nombre_completo)})
            if ctx.amarillas.get(_clave(j), 0) >= 2:
                _emitir(ctx, eventos, {**base, "tipo": "roja", "motivo": "doble amarilla", "partidos": 1,
                                       "detalle": random.choice(_DOBLE_AMARILLA).format(j=j.nombre_completo)})
        elif tipo == "roja":
            _emitir(ctx, eventos, {**base, "tipo": tipo, "motivo": "directa", "partidos": 1,
                                   "detalle": random.choice(_ROJA).format(j=j.nombre_completo)})
        else:
            _emitir(ctx, eventos, {**base, "tipo": tipo, "dias": random.randint(*ef["dias"]),
                                   "detalle": random.choice(_LESION).format(j=j.nombre_completo)})
            _relevo_lesion(ctx, eventos, lado, equipos[lado], m, j)


def _incidencias_minuto(m: int, local, visitante, ctx, eventos: list) -> None:
    """
    v4.0.0: tarjetas, lesiones, penales fallados, faltas y cambios de la IA de un minuto.
    Las lesiones y sanciones quedan en ctx.incidencias (se escriben en el jugador al cierre).
    Un solo número al azar por equipo decide si pasa algo (corre 180 veces por partido × 16 ligas).
    """
    def emitir(ev):
        _emitir(ctx, eventos, ev)

    for lado, eq in (("l", local), ("v", visitante)):
        cancha = ctx.en_cancha[lado]
        if not cancha:
            continue
        r = random.random()
        amb = ctx.ambiente
        k_tarj = getattr(ctx, "factor_tarjetas", 1.0)
        c_penal, c_falta = _C_PENAL, _C_FALTA
        if amb is not None:
            k_tarj *= amb.tarjetas[lado]
            c_penal = _C_LESION + PROB_PENAL_FALLADO * amb.penales[lado]
            c_falta = c_penal + PROB_FALTA_MIN * amb.faltas[lado]
        otro = "v" if lado == "l" else "l"
        tac = _tactica(ctx, otro, visitante if lado == "l" else local, eq)
        if tac is not None:
            k_tarj *= tac["tarjetas"]            # lo fuerte que este equipo mete la pierna
        if k_tarj != 1.0:     # v0.4.23.0: tono agresivo en la prensa: más tarjetas para los dos equipos
            r = _remapear_sorteo_tarjetas(r, k_tarj)
        if r < c_falta:
            base = {"minuto": m, "equipo_id": ctx.ids_equipo.get(lado), "lado": lado}
            campo = [j for j in cancha if getattr(j, "posicion", "") != "POR"] or cancha
            if r < _C_AMARILLA:
                perro = tac["perro"] if tac is not None else None        # el que marca al crack pega más
                j = random.choices(campo, weights=[(2 if getattr(x, "posicion", "") in ("DEF", "MED") else 1)
                                                   * (_O.MARCADOR_TARJETA if x is perro else 1)
                                                   for x in campo])[0]
                emitir({**base, "tipo": "amarilla", "jugador": j, "jugador_id": j.id,
                        "detalle": random.choice(_AMARILLA).format(j=j.nombre_completo)})
                if ctx.amarillas.get(_clave(j), 0) >= 2:
                    emitir({**base, "tipo": "roja", "jugador": j, "jugador_id": j.id, "motivo": "doble amarilla",
                            "partidos": 1, "detalle": random.choice(_DOBLE_AMARILLA).format(j=j.nombre_completo)})
            elif r < _C_ROJA:
                j = random.choice(campo)
                emitir({**base, "tipo": "roja", "jugador": j, "jugador_id": j.id, "motivo": "directa",
                        "partidos": 2 if random.random() < 0.2 else 1,
                        "detalle": random.choice(_ROJA).format(j=j.nombre_completo)})
            elif r < _C_LESION:
                # se acepta según la energía media (más cansados, más lesiones) y los que quedan
                energias = [(j.energia_vivo if j.energia_vivo is not None else j.energia) for j in cancha]
                riesgos = [factor_lesion(e, x) for e, x in zip(energias, cancha)]
                acepta = sum(riesgos) / len(riesgos) / _FACTOR_LESION_MAX * len(cancha) / 11
                if random.random() < acepta:
                    j = random.choices(cancha, weights=riesgos)[0]
                    emitir({**base, "tipo": "lesion", "jugador": j, "jugador_id": j.id,
                            "dias": duracion_lesion(),
                            "detalle": random.choice(_LESION).format(j=j.nombre_completo)})
                    _relevo_lesion(ctx, eventos, lado, eq, m, j)
            elif r < c_penal:
                # los penales convertidos salen de los goles normales (ver _evento_jugada)
                j = max(campo, key=lambda x: getattr(x, "penales", 0) or 0)
                emitir({**base, "tipo": "penal_fallado", "jugador": j, "jugador_id": j.id,
                        "detalle": random.choice(_PENAL_FALLO).format(j=j.nombre_completo, eq=eq.nombre)})
            else:   # falta peligrosa: solo comentario
                j = random.choice(campo)
                eventos.append({**base, "tipo": "falta", "jugador": j, "jugador_id": j.id,
                                "detalle": random.choice(_FALTA).format(j=j.nombre_completo)})
        # Cambios de la IA por cansancio
        if ((MINUTO_CAMBIOS_IA[0] <= m <= MINUTO_CAMBIOS_IA[1] or _RJ.en_prorroga(m)) and ctx.auto_cambios.get(lado)
                and random.random() < PROB_CAMBIO_IA_MIN):
            objetivo = ctx.objetivo_cambios.setdefault(lado, random.randint(4, 5))
            if ctx.cambios.get(lado, 0) < (ctx.tope(lado) if _RJ.en_prorroga(m) else min(objetivo, ctx.tope_cambios)):
                par = elegir_cambio_ia(ctx, lado, eq, m)
                if par:
                    emitir(evento_cambio(m, lado, eq, par[0], par[1]))


def _nombre_dt(ctx, lado: str, equipo) -> tuple:
    """(nombre para el relato, probabilidad de reaccionar según lo capaz que es)."""
    nombre, calif = (ctx.ambiente.dt.get(lado) if ctx.ambiente is not None else None) or ("", None)
    nombre = nombre or getattr(equipo, "dt_nombre", "") or f"El DT de {equipo.nombre}"
    return nombre, PROB_REACCION if calif is None else max(0.2, min(0.9, calif / 100))


def _reaccion_ia(m: int, lado: str, equipo, rival, ventaja: int, ctx, eventos: list) -> None:
    """
    La IA reacciona si va perdiendo: en el descanso cambia al estilo que mejor le va contra el tuyo entre
    los que conoce (el suyo, los que ha practicado y los afines a su formación); desde el 60 y por 2+,
    cambia un defensa por un delantero. Todo queda en eventos: el ctx revelado hace lo mismo.
    """
    if ventaja >= 0 or not (m == 46 or (m >= MINUTO_FORMACION and ventaja <= -2)):
        return
    dt, prob = _nombre_dt(ctx, lado, equipo)
    base = {"minuto": m, "lado": lado, "equipo_id": getattr(equipo, "id", None)}
    if m == 46:
        if random.random() >= prob:
            return
        from alpha_football.formaciones import afines
        actual = _estilo(ctx, lado, equipo)
        suyo = _estilo(ctx, "v" if lado == "l" else "l", rival)
        formacion = getattr(getattr(equipo, "alineacion_activa", None), "formacion", None) or formacion_de(equipo)
        conocidos = sorted({actual, *afines(formacion), *(getattr(equipo, "tactica_familiaridad", None) or {})})

        def le_va(e):
            return bono_estilo(e, suyo) - bono_estilo(suyo, e)
        mejor = max(le_va(e) for e in conocidos)
        if mejor <= le_va(actual):
            return
        nuevo = random.choice([e for e in conocidos if le_va(e) == mejor])
        _emitir(ctx, eventos, {**base, "tipo": "estilo", "estilo": nuevo,
                               "detalle": random.choice(_LIBRETO).format(dt=dt, e=NOMBRE_ESTILO.get(nuevo, nuevo))})
        return
    if ((lado, "formacion") in ctx.reacciones or ctx.cambios.get(lado, 0) >= ctx.tope(lado)
            or random.random() >= PROB_FORMACION * prob * 2):
        return
    defensas = [j for j in ctx.en_cancha[lado]
                if _P.PUESTOS.get(ctx.puestos.get(_clave(j), ""), ("", ""))[1] == "DEF"]
    delanteros = [j for j in suplentes_disponibles(ctx, lado, equipo) if getattr(j, "posicion", "") == "DEL"]
    if len(defensas) <= MIN_DEFENSAS - 1 or not delanteros:
        return
    sale = min(defensas, key=lambda j: energia_viva(ctx, lado, equipo, j, m))
    entra = max(delanteros, key=lambda j: getattr(j, "overall", 0))
    ev = evento_cambio(m, lado, equipo, sale, entra)
    ev.update(puesto="DC", reaccion="formacion",
              detalle=random.choice(_AL_ATAQUE).format(dt=dt, s=sale.nombre_completo, e=entra.nombre_completo))
    _emitir(ctx, eventos, ev)


def _pizarra_ia(m: int, lado: str, equipo, rival, ventaja: int, ctx, eventos: list) -> None:
    """El DT rival mira cómo juegas TÚ y cambia una cosa para hacerte daño (o para dejar de sufrirlo). Solo en tus
    partidos: entre clubes de la IA mandan los estilos, como siempre."""
    otro = "v" if lado == "l" else "l"
    if ctx.auto_cambios.get(otro, True) or m not in _O.minutos_dt() or not ctx.en_cancha[lado] or not ctx.en_cancha[otro]:
        return
    dt, capaz = _nombre_dt(ctx, lado, equipo)
    cambio = _O.decidir(_lado_plan(ctx, lado, equipo), _lado_plan(ctx, otro, rival), ventaja, m, capaz)
    if cambio:
        _emitir(ctx, eventos, {"minuto": m, "tipo": "plan", "lado": lado, "equipo_id": getattr(equipo, "id", None),
                               "cambio": cambio, "detalle": f"{dt} {_O.frase(cambio)}."})


def _lado_plan(ctx, lado: str, equipo) -> tuple:
    """(equipo, plan de hoy, estilo de hoy, los que están en cancha, sus puestos): lo que comparan las funciones de ordenes.py."""
    estilo = _estilo(ctx, lado, equipo)
    return equipo, _O.plan(equipo, estilo, ctx.planes.get(lado)), estilo, ctx.en_cancha[lado], ctx.puestos


CADA_CANSANCIO = 5          # cada cuántos minutos se vuelve a mirar la energía de los que están en la cancha


def gasto_de_lado(ctx, lado: str, equipo):
    """Función jugador -> por cuánto se multiplica su gasto hoy: estilo, clima, presión y ritmo, papel y marca. La usan
    el motor, el cierre del partido y las pantallas: la barra que se ve es la energía con la que se juega."""
    from alpha_football.estilos import factor_gasto_estilo
    mult = factor_gasto_estilo(_estilo(ctx, lado, equipo))
    if ctx is None:
        return lambda j: mult
    if ctx.ambiente is not None:
        mult *= ctx.ambiente.gasto[lado]
    if not (ctx.planes.get(lado) or getattr(equipo, "ordenes", None)):
        return lambda j: mult
    _e, plan, estilo = _lado_plan(ctx, lado, equipo)[:3]
    mult *= _O.gasto(plan, estilo)
    marcador = _O.perro(ctx.en_cancha[lado]) if _O.marcado(plan, ctx.en_cancha["v" if lado == "l" else "l"]) is not None else None
    return lambda j: mult * _O.gasto_de(j, plan, marcador, ctx.puestos.get(_clave(j)))


def energia_viva(ctx, lado: str, equipo, j, minuto: int, mult=None) -> float:
    """La energía (0-100) con la que `j` llega a `minuto`, o con la que salió. `mult`: gasto_de_lado ya hecho (en bucles)."""
    from alpha_football.energia import gasto_por_minuto
    k = _clave(j)
    jugado = 0
    if k in ctx.entrada:
        hasta = ctx.transcurrido(minuto)
        if k in ctx.salida:
            hasta = min(hasta, ctx.transcurrido(ctx.salida[k]))
        jugado = max(0, hasta - ctx.transcurrido(ctx.entrada[k]))
    gasto = gasto_por_minuto(j) * (mult or gasto_de_lado(ctx, lado, equipo))(j) * jugado
    return max(0.0, min(100.0, float(getattr(j, "energia", 100.0)) - gasto + ctx.energia.get(k, 0)))


def _cansar_lado(ctx, lado: str, equipo, minuto: int, gastos: dict) -> None:
    """Lo mismo que energia_viva para todos los de la cancha. `gastos` guarda lo que gasta cada uno por minuto, que
    no cambia en el partido: recalcularlo cada cinco minutos era la quinta parte de una jornada."""
    mult, hasta = gasto_de_lado(ctx, lado, equipo), ctx.transcurrido(minuto)
    entrada, salida, extra = ctx.entrada, ctx.salida, ctx.energia
    for j in list(ctx.en_cancha[lado]):
        k = _clave(j)
        jugado = 0
        if k in entrada:
            fin = min(hasta, ctx.transcurrido(salida[k])) if k in salida else hasta
            jugado = max(0, fin - ctx.transcurrido(entrada[k]))
        g = gastos.get(k)
        if g is None:
            g = gastos[k] = _gasto_por_minuto(j)
        j.energia_vivo = max(0.0, min(100.0, float(getattr(j, "energia", 100.0)) - g * mult(j) * jugado + extra.get(k, 0)))


def _simular_minutos(local, visitante, jl, jv, minutos, gl, gv, narrativa, al, dl, av, dv,
                     eventos, suerte_l, suerte_v, ment_l, ment_v, d, previas,
                     ctx: Any = None) -> tuple[int, int]:
    """
    v4.0.0: con `ctx` juegan los de ctx.en_cancha y hay incidencias (tarjetas, lesiones, cambios).
    v2.5.0: simula un tramo de minutos resolviendo la mentalidad de cada lado. Un lado en
    'ia' la recalcula cada minuto con el marcador; cada cambio queda como evento
    'mentalidad' (el valor inicial no). `previas` guarda la última de cada lado entre tramos.
    """
    primer = minutos[0] if len(minutos) else 1
    if ctx is not None:
        jl, jv = ctx.en_cancha['l'], ctx.en_cancha['v']
    amb = ctx.ambiente if ctx is not None else None

    def cansar(minuto: int) -> tuple:
        """Pone a cada uno la energía con la que llega a `minuto` y devuelve las probabilidades de ataque con ella."""
        from alpha_football.energia import energia_en_minuto
        en_l, en_v = (ctx.en_cancha['l'], ctx.en_cancha['v']) if ctx is not None else (jl, jv)      # los de ahora: hubo cambios y rojas
        for lado, eq, lista in (('l', local, en_l), ('v', visitante, en_v)):
            if ctx is not None:
                _cansar_lado(ctx, lado, eq, minuto - 1, gastos)
                continue
            mult = gasto_de_lado(ctx, lado, eq)
            for j in list(lista):
                j.energia_vivo = energia_en_minuto(j, minuto - 1, mult(j))
        p = _probs_ataque(local, visitante, en_l, en_v)
        if amb is not None and amb.k_tecnica != 1.0:      # la posesión por técnica se empareja
            p = tuple(PROB_ATAQUE + (x - PROB_ATAQUE) * amb.k_tecnica for x in p)
        if ctx is not None and sum(p):
            planes = [_O.plan(eq, _estilo(ctx, lado, eq), ctx.planes.get(lado)) for lado, eq in (('l', local), ('v', visitante))]
            pelota.update(base=_PO.base(p[0] / sum(p), *planes, len(en_l), len(en_v)), contras=[_PO.sale_a_la_contra(x) for x in planes])
        return p
    pelota: dict = {}
    gastos: dict = {}
    vaiven = sum(map(ord, f"{getattr(local, 'nombre', '')}{getattr(visitante, 'nombre', '')}"))
    probs = cansar(primer)
    # Si el tramo llega al final, los descuentos de los incidentes lo alargan sobre la marcha
    hasta_el_final = ctx is not None and len(minutos) > 0 and minutos[-1] > 45 and minutos[-1] >= ctx.fin
    m = primer - 1
    while len(minutos) and m < (max(minutos[-1], ctx.fin) if hasta_el_final else minutos[-1]):
        m += 1
        if m > primer and (m - primer) % CADA_CANSANCIO == 0:
            probs = cansar(m)
        if m == _RJ.INICIO + 1 and ctx is not None:      # el cambio extra tapa al lesionado que se quedó sin relevo
            for lado_x, eq_x in (("l", local), ("v", visitante)):
                if (herido := ctx.lesionado_sin_relevo(lado_x)) is not None:
                    _relevo_lesion(ctx, eventos, lado_x, eq_x, m, herido)
        ml = (_decidir_mentalidad(d, m, gl, gv, True) if ment_l == "ia"
              else normalizar_mentalidad(ment_l))
        mv = (_decidir_mentalidad(-d, m, gv, gl, False) if ment_v == "ia"
              else normalizar_mentalidad(ment_v))
        for lado, eq, mm in (("l", local, ml), ("v", visitante, mv)):
            if lado in previas and previas[lado] != mm and eventos is not None:
                eventos.append({
                    "minuto": m, "tipo": "mentalidad", "equipo_id": getattr(eq, "id", None),
                    "mentalidad": mm,
                    "detalle": f"{getattr(eq, 'nombre', 'Equipo')} pasa a {NOMBRE_MENTALIDAD[mm]}",
                })
            previas[lado] = mm
        if ctx is not None and eventos is not None:
            for lado, eq, rival, ment, ventaja in (("l", local, visitante, ment_l, gl - gv),
                                                   ("v", visitante, local, ment_v, gv - gl)):
                if ment == "ia" and ctx.auto_cambios.get(lado):
                    _pizarra_ia(m, lado, eq, rival, ventaja, ctx, eventos)
        if ctx is not None and eventos is not None and m > 45:
            for lado, eq, rival, ment, ventaja in (("l", local, visitante, ment_l, gl - gv),
                                                   ("v", visitante, local, ment_v, gv - gl)):
                if ment == "ia" and ctx.auto_cambios.get(lado):
                    _reaccion_ia(m, lado, eq, rival, ventaja, ctx, eventos)
        de_ahora = probs
        if pelota:
            ctx.posesion[m] = _PO.en_minuto(pelota['base'], ml, mv, gl - gv, m, vaiven)
            mas_l, mas_v, ctx.peligro['l'], ctx.peligro['v'] = _PO.efecto(ctx.posesion[m], *pelota['contras'])
            de_ahora = (probs[0] * mas_l, probs[1] * mas_v)
        gl, gv = procesar_minuto(
            m, local, visitante, jl, jv, gl, gv, narrativa, al, dl, av, dv,
            eventos_acumulados=eventos, suerte_l=suerte_l, suerte_v=suerte_v,
            ment_l=ml, ment_v=mv, probs=de_ahora, ctx=ctx,
        )
        if ctx is not None and eventos is not None:
            _incidencias_minuto(m, local, visitante, ctx, eventos)
            _incidente_minuto(m, local, visitante, ctx, eventos)
    return gl, gv


def simular_rango(
    local:     Equipo,
    visitante: Equipo,
    min_inicio: int,
    min_fin:    int,
    mult:       Optional[dict] = None,
    eventos:    Optional[list] = None,
    goles_previos: tuple = (0, 0),
    ment_l:     str = "ia",
    ment_v:     str = "ia",
    ctx:        Any = None,
) -> tuple[int, int, list]:
    """
    v4.0.0: `ctx` (partido_ctx.EstadoPartido) se MUTA con lo que pase en el tramo; quien quiera
    conservar el suyo pasa `ctx.copia()`. El lado del user (auto_cambios False) se resincroniza
    con su alineación (cambios hechos en el menú táctico). Sin ctx se crea uno interno.

    Simula SOLO los minutos [min_inicio, min_fin] (inclusive) entre dos equipos.

    Permite al frontend simular una mitad a la vez: la decisión de medio tiempo
    (multiplicadores atk_l/def_l/atk_v/def_v en `mult`) afecta de verdad la 2ª mitad,
    porque esos minutos se simulan DESPUÉS de elegir la charla. Reutiliza procesar_minuto.

    v2.3.6: `goles_previos` = marcador antes del tramo (para el freno a las goleadas) y
    `mult` puede traer 'suerte_l'/'suerte_v' (la suerte sorteada al inicio del partido,
    para que no cambie entre mitades). Sin ellas se sortea una nueva.

    Retorna (goles_local_del_rango, goles_visitante_del_rango, eventos_acumulados).
    """
    m = mult or {}
    # v0.7: la sinergia (formación/táctica/familiaridad) también afecta tramos sueltos.
    al = float(m.get("atk_l", 1.0)) * synergy_equipo(local, con_clave=False)
    dl = float(m.get("def_l", 1.0))
    av = float(m.get("atk_v", 1.0)) * synergy_equipo(visitante, con_clave=False)
    dv = float(m.get("def_v", 1.0))
    # v0.8.1: solo los 11 titulares.
    jl = _once_titular(local)
    jv = _once_titular(visitante)
    ev = eventos if eventos is not None else []
    # v0.8.5: guard de plantilla vacía (ver simular_partido) para no romper el motor.
    if not jl or not jv:
        return 0, 0, ev
    from alpha_football import partido_ctx as _pc
    if ctx is None:
        ctx = _pc.nuevo_estado(local, visitante, jl, jv)
    else:
        for lado, eq in (('l', local), ('v', visitante)):
            if not ctx.auto_cambios.get(lado, True):
                _pc.resincronizar_user(ctx, lado, _once_titular(eq), int(min_inicio) - 1, eq)
    brecha = _media(jl) - _media(jv)
    if 'suerte_l' in m and 'suerte_v' in m:
        sl, sv = float(m['suerte_l']), float(m['suerte_v'])
    else:
        sl, sv = sortear_suerte(local, visitante, brecha=brecha)
    gl0, gv0 = int(goles_previos[0]), int(goles_previos[1])
    # v2.5.0: mentalidad. La del inicio del tramo es la que decidiría la IA en el minuto
    # anterior, así un cambio en el primer minuto del tramo también genera evento.
    d = brecha if "ia" in (ment_l, ment_v) else 0.0
    previas: dict = {}
    if int(min_inicio) > 1:
        m0 = int(min_inicio) - 1
        previas["l"] = (_decidir_mentalidad(d, m0, gl0, gv0, True) if ment_l == "ia"
                        else normalizar_mentalidad(ment_l))
        previas["v"] = (_decidir_mentalidad(-d, m0, gv0, gl0, False) if ment_v == "ia"
                        else normalizar_mentalidad(ment_v))
    gl, gv = _simular_minutos(local, visitante, jl, jv, range(int(min_inicio), int(min_fin) + 1),
                              gl0, gv0, False, al, dl, av, dv, ev,
                              sl + PESO_MEDIA * brecha, sv - PESO_MEDIA * brecha, ment_l, ment_v, d, previas,
                              ctx=ctx)
    for j in list(jl) + list(jv) + list(ctx.jugadores.values()):
        j.energia_vivo = None
    return gl - gl0, gv - gv0, ev


def simular_penales(
    moral_local:     float,
    moral_visitante: float,
    base_prob:       float = 0.50,
) -> bool:
    """
    Desempata por tandas de penales.
    Retorna True si gana el equipo con moral_local.
    La diferencia de moral ajusta la prob base en hasta ±7.5pp.
    """
    ajuste = (moral_local - moral_visitante) * 0.003
    prob   = min(max(base_prob + ajuste, 0.25), 0.75)
    return random.random() < prob


# ── Tabla de posiciones (Liga) ────────────────────────────────────────────────

def inicializar_tabla(equipos: list) -> dict[str, Standing]:
    """Crea una tabla vacía para una lista de Equipo."""
    return {e.nombre: Standing(equipo=e.nombre) for e in equipos}


def actualizar_tabla(tabla: dict[str, Standing], res: Resultado) -> None:
    """Aplica el resultado de un partido a la tabla de liga."""
    l = tabla[res.equipo_local]
    v = tabla[res.equipo_visitante]
    l.pj += 1; v.pj += 1
    l.gf += res.goles_local;      l.gc += res.goles_visitante
    v.gf += res.goles_visitante;  v.gc += res.goles_local
    if res.goles_local > res.goles_visitante:
        l.g += 1; l.pts += 3; v.p += 1
    elif res.goles_visitante > res.goles_local:
        v.g += 1; v.pts += 3; l.p += 1
    else:
        l.e += 1; v.e += 1; l.pts += 1; v.pts += 1


def tabla_ordenada(tabla: dict[str, Standing]) -> list[Standing]:
    """Ordena standings: pts → diferencia de goles → goles a favor."""
    return sorted(tabla.values(), key=lambda s: (s.pts, s.dg, s.gf), reverse=True)
