# -*- coding: utf-8 -*-
"""
Árbitros con personalidad, clima y cancha. Un `Ambiente` por partido del user (liga o copa), fijo por
semilla (temporada, jornada y clubes: recargar no lo cambia). Viaja en ctx.ambiente y el motor lo lee
minuto a minuto, así lo visto en vivo y lo simulado son lo mismo. Sin pygame.
"""
from __future__ import annotations

import logging
import random

logger = logging.getLogger(__name__)

ARBITROS = (
    ("Mateu Lagrimón", "tarjetero"), ("Anthony Talonario", "tarjetero"),
    ("Facundo Siga-Siga", "permisivo"), ("Clemente Turrón", "permisivo"),
    ("Byron Mareado", "localista"), ("Néstor Paisano", "localista"),
    ("Michael Sinlentes", "ciego"), ("Howard Topo", "ciego"),
    ("Pierluigi Colirio", "protagonista"), ("Szymon Marciano", "protagonista"),
    ("Piero Mazamorra", "apurado"), ("Wílmar Afanado", "apurado"),
)
FRASE_ARBITRO = {
    "tarjetero": "saca amarilla hasta por saludar.",
    "permisivo": "si no hay sangre, siga siga.",
    "localista": "cena con la directiva local.",
    "ciego": "pita de oído y a los dos.",
    "protagonista": "quiere salir en la foto, con penales y descuento.",
    "apurado": "tiene almuerzo y adiciona poquito.",
}
# (local, visitante)
TARJETAS = {"tarjetero": (1.5, 1.5), "permisivo": (0.5, 0.5), "localista": (0.65, 1.0), "ciego": (1.2, 1.2)}
PENALES = {"localista": (1.4, 0.7), "ciego": (1.5, 1.5), "protagonista": (1.4, 1.4)}
FALTAS = {"ciego": (2.0, 2.0)}
ADICION = (3, 10)
ADICION_APURADO = (1, 2)
EXTRA_PROTAGONISTA = 2

NOMBRE_CLIMA = {"lluvia": "Lluvia", "calor": "Calor", "altura": "Altura", "potrero": "Potrero"}
FRASE_CLIMA = {
    "lluvia": "balón jabonoso, más errores y choques.",
    "calor": "todos se cansan un 20 % más.",
    "altura": "el visitante busca aire y se cansa antes.",
    "potrero": "la técnica vale menos que la canilla.",
}
CIUDADES_ALTAS = frozenset({"Bogotá", "Quito", "La Paz", "Tunja", "Zipaquirá", "Pasto", "Manizales", "Cuenca",
                            "Ambato", "Pelileo", "Riobamba", "Ibarra", "Sangolquí", "San Antonio de Pichincha"})
PROB_LLUVIA = 0.14
PROB_CALOR = 0.10
PROB_POTRERO = 0.30                # solo en clubes chicos de 2ª o de Sudamérica
ESTRELLAS_POTRERO = 3.0
PROB_CLIMA_PROPIO = 0.6
GASTO_CALOR = 1.20
GASTO_ALTURA = 1.25                # solo el visitante
AHOGO_ALTURA = 0.96                # ataque del visitante desde MINUTO_AHOGO
MINUTO_AHOGO = 60
K_TECNICA = {"lluvia": 0.85, "potrero": 0.75}   # cuánto pesa la ventaja de técnica (1 = normal)
ATAQUE_LLUVIA = 0.98
GOL_EXTRA_LLUVIA = 0.02            # al arquero se le escapa
TARJETAS_LLUVIA = 1.15
TARJETAS_ENEMIGO = 1.25
FALTAS_CLASICO = 1.15            # en un clásico o contra un enemigo también se pega más


# La víspera del rival (la tuya sale de tu semana de entrenamiento: energia.piernas)
PROB_PESADAS, PROB_FRESCAS = 0.25, 0.25
GASTO_PESADAS, GASTO_FRESCAS, RINDE_PESADAS = 1.10, 0.95, 0.98
FRASE_VISPERA = {1: "Ayer se mataron entrenando: llegan con las piernas pesadas.",
                 -1: "Ayer descansaron: llegan frescos."}


class Ambiente:
    """Lo que rodea un partido. Sin argumentos es neutro (no cambia nada)."""

    def __init__(self, arbitro: str = "", tipo: str = "", clima: str = "normal", enemigo: str = "",
                 dt: dict | None = None, clasico: bool = False):
        self.arbitro, self.tipo, self.clima, self.enemigo = arbitro, tipo, clima, enemigo
        self.clasico = clasico
        self.estadio = ""                        # «Spotifai Camp Noob»; solo en liga
        self.dt = dt or {}                       # lado -> (nombre del DT, calificación)
        extra = (TARJETAS_LLUVIA if clima == "lluvia" else 1.0) * (TARJETAS_ENEMIGO if enemigo or clasico else 1.0)
        self.tarjetas = {k: v * extra for k, v in zip("lv", TARJETAS.get(tipo, (1.0, 1.0)))}
        self.penales = dict(zip("lv", PENALES.get(tipo, (1.0, 1.0))))
        pica = FALTAS_CLASICO if enemigo or clasico else 1.0
        self.faltas = {k: v * pica for k, v in zip("lv", FALTAS.get(tipo, (1.0, 1.0)))}
        calor = GASTO_CALOR if clima == "calor" else 1.0
        self.gasto = {"l": calor, "v": GASTO_ALTURA if clima == "altura" else calor}
        self.ahogo = {"l": 1.0, "v": AHOGO_ALTURA if clima == "altura" else 1.0}
        self.rinde = {"l": 1.0, "v": 1.0}
        self.piernas = {}                        # lado del rival -> 1 pesadas, -1 frescas (cómo entrenó la víspera)
        self.clave = ""                          # la semilla de este partido: el plan del rival sale de aquí
        self.k_tecnica = K_TECNICA.get(clima, 1.0)
        self.ataque = ATAQUE_LLUVIA if clima == "lluvia" else 1.0
        self.gol_extra = GOL_EXTRA_LLUVIA if clima == "lluvia" else 0.0

    def vispera(self, lado: str, piernas: int) -> None:
        """El rival también entrena: si se pasó la víspera llega fundido; si descansó, fresco."""
        self.piernas[lado] = piernas
        self.gasto[lado] *= {1: GASTO_PESADAS, -1: GASTO_FRESCAS}.get(piernas, 1.0)
        self.rinde[lado] = RINDE_PESADAS if piernas == 1 else 1.0

    def linea_vispera(self) -> str:
        p = next(iter(self.piernas.values()), 0)
        return FRASE_VISPERA.get(p, "")

    def adicion(self, rng=None) -> int:
        azar = rng or random
        if self.tipo == "apurado":
            return azar.randint(*ADICION_APURADO)
        return azar.randint(*ADICION) + (EXTRA_PROTAGONISTA if self.tipo == "protagonista" else 0)

    def linea_arbitro(self) -> str:
        return f"Pita {self.arbitro}: {FRASE_ARBITRO.get(self.tipo, '')}" if self.arbitro else ""

    def linea_clima(self) -> str:
        return f"{NOMBRE_CLIMA[self.clima]}: {FRASE_CLIMA[self.clima]}" if self.clima in NOMBRE_CLIMA else ""

    def evento(self) -> dict:
        """Frase del relato inicial."""
        texto = " ".join(t for t in (self.linea_arbitro(), self.linea_clima()) if t)
        if self.estadio:
            texto = f"Se juega en {self.estadio}. {texto}"
        if self.enemigo:
            texto += f" Y ojo: {self.enemigo} es ENEMIGO."
        elif self.clasico:
            texto += " Y es un CLÁSICO: hoy pegan hasta los suplentes."
        return {"minuto": 1, "tipo": "ambiente", "detalle": texto.strip()}


def _es_potrero_posible(estado: dict, local) -> bool:
    if float(getattr(local, "estrellas", 5.0) or 5.0) > ESTRELLAS_POTRERO:
        return False
    if int(getattr(local, "division", 1) or 1) == 2:
        return True
    try:
        from alpha_football import temporadas as T
        return any(local in liga.equipos for liga, _t, _d in T.ligas(estado, T.paises_de("sudamerica")))
    except Exception as e:
        logger.error(f"ambiente: no se pudo saber la liga del local: {e}")
        return False


def clima_de(estado: dict, local, visitante, azar) -> str:
    alto = lambda eq: str(getattr(eq, "ciudad", "")) in CIUDADES_ALTAS
    if alto(local) and not alto(visitante):
        return "altura"
    propio = (getattr(local, 'extras', None) or {}).get('clima')       # puesto en el editor
    if propio == 'altura' and not alto(visitante):
        return "altura"
    if propio in ('lluvia', 'calor', 'potrero') and azar.random() < PROB_CLIMA_PROPIO:
        return propio
    r = azar.random()
    if r < PROB_LLUVIA:
        return "lluvia"
    if r < PROB_LLUVIA + PROB_CALOR:
        return "calor"
    if _es_potrero_posible(estado, local) and azar.random() < PROB_POTRERO:
        return "potrero"
    return "normal"


def para_partido(estado: dict, local, visitante, match_mode: str = "liga") -> Ambiente:
    """El ambiente de ESTE partido (neutro en amistosos o si algo falla)."""
    try:
        if match_mode == "amistoso" or local is None or visitante is None:
            return Ambiente()
        if match_mode == "copa":
            fecha = str((estado.get("partido_copa_dict") or {}).get("id", ""))
        else:
            fecha = str(getattr(estado.get("partido_actual"), "jornada", None)
                        or getattr(estado.get("liga"), "jornada_actual", 1))
        azar = random.Random(f"ambiente|{estado.get('temporada', 1)}|{match_mode}|{fecha}|"
                             f"{local.nombre}|{visitante.nombre}")
        arbitro, tipo = azar.choice(ARBITROS)
        clima = clima_de(estado, local, visitante, azar)
        mi = estado.get("mi_equipo")
        enemigo, dt = "", {}
        try:
            from alpha_football import enemigos as EN, entrenadores as DT
            for lado, eq in (("l", local), ("v", visitante)):
                if mi is not None and getattr(eq, "id", None) == getattr(mi, "id", -1):
                    continue
                if EN.es_enemigo(estado, eq.nombre):
                    enemigo = eq.nombre
                d = DT.dt_de(estado, eq)
                if d:
                    dt[lado] = (d.get("nombre", ""), d.get("calif"))
        except Exception as e:
            logger.error(f"ambiente: sin datos del rival: {e}")
        from alpha_football.data.clasicos import es_clasico
        amb = Ambiente(arbitro, tipo, clima, enemigo, dt, es_clasico(local, visitante))
        if match_mode == "liga":
            from alpha_football import estadios
            amb.estadio = estadios.nombre(estado, local)
        amb.clave = f"{estado.get('temporada', 1)}|{match_mode}|{fecha}|{local.nombre}|{visitante.nombre}"
        if mi is not None and getattr(local, "id", None) == getattr(mi, "id", -1):
            from alpha_football import ciudad      # tu estadio empuja cuando juegas en casa (1.0 sin obras)
            amb.rinde["l"] *= ciudad.factor(estado, "empuje")
        elif mi is not None and getattr(visitante, "id", None) == getattr(mi, "id", -1):
            from alpha_football import ciudad      # y tu sala de análisis viaja contigo
            amb.rinde["v"] *= ciudad.factor(estado, "rinde")
        for lado, (_n, calif) in dt.items():
            capaz = 0.5 if calif is None else max(0.0, min(1.0, calif / 100))
            sorteo = random.Random(f"vispera|{amb.clave}|{lado}").random()
            pesadas = PROB_PESADAS * (1.4 - capaz)          # el buen DT calcula mejor la carga
            amb.vispera(lado, 1 if sorteo < pesadas else -1 if sorteo > 1 - PROB_FRESCAS * (0.4 + capaz) else 0)
        return amb
    except Exception as e:
        logger.error(f"ambiente: partido sin árbitro ni clima: {e}")
        return Ambiente()
