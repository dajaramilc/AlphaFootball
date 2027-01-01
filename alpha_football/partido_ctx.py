# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — ESTADO VIVO DEL PARTIDO (v4.0.0)
Quién está en cancha, tarjetas, cambios, notas, goles, minutos e incidencias de UN partido.
El motor genera eventos y los aplica aquí; la pantalla en vivo aplica los mismos eventos a su
copia a medida que los revela. `aplicar_evento` es la ÚNICA función que modifica el estado.
Las lesiones/sanciones NO se escriben en el jugador hasta el cierre del partido (incidencias):
si se escribieran antes, `_once_titular` metería un suplente por su cuenta.
Claves: `clave(j)` = identidad del objeto. `jugador.id` solo es único DENTRO de un equipo (dos
rivales pueden compartir ids), así que los eventos llevan los objetos (`jugador`, `asistente`,
`defensor`, `sale`, `entra`) además de `jugador_id` (compatibilidad con la UI).
"""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from typing import Optional

from alpha_football import reloj_partido as RJ

from alpha_football.capitan import del_partido
from alpha_football.formaciones import puestos_detalle

logger = logging.getLogger(__name__)

NOTA_BASE = 6.0
DELTA_NOTA = {'gol': 1.2, 'asistencia': 0.7, 'atajada': 0.5, 'tiro': -0.2, 'ocasion': -0.2,
              'amarilla': -0.4, 'roja': -2.0, 'penal_fallado': -0.8, 'batido': -0.4, 'defensa': 0.15}
GOL_EQUIPO = 0.2            # cada gol: +0.2 a los que están en cancha del que anota, -0.2 al rival
BONO_VALLA = 0.5            # DEF/POR con >= 60' y su equipo sin goles en contra
BONO_RESULTADO = {'G': 0.5, 'E': 0.0, 'P': -0.4}
RUIDO = 0.3
MAX_CAMBIOS = 5             # uno más si hay prórroga (EstadoPartido.tope_cambios)
MAX_ADICION = 15            # tope de minutos de adición, con los descuentos de los incidentes
# v4.6.0: cada baja (roja / lesión sin cambio) castiga según la LÍNEA que queda con hueco:
# (ocasiones, ataque, defensa) por hueco, acumulativo con 9, 8... Calibrado SIMULANDO (el motor
# amplifica mucho los multiplicadores) para que en promedio (4-3-3, DEF/MED ven más rojas) cueste
# lo mismo que el viejo 0.90/0.85/0.85 por baja. Con 10 desde el min 1: sin DEL ~-68% goles a
# favor y +9% en contra; sin DEF ~-36% a favor y +70% en contra; sin MED ~-54% y +37%.
MULT_HUECO = {
    'POR': (1.00, 1.00, 0.70),   # ataja un jugador de campo
    'DEF': (0.95, 0.88, 0.81),
    'MED': (0.89, 0.83, 0.88),
    'DEL': (0.83, 0.76, 0.96),
}


@dataclass
class EstadoPartido:
    en_cancha: dict                                 # {'l': [Jugador], 'v': [Jugador]}
    auto_cambios: dict                              # {'l': bool, 'v': bool} (False = lo decide el user)
    ids_equipo: dict                                # {'l': equipo.id, 'v': equipo.id}
    amarillas: dict = field(default_factory=dict)
    expulsados: dict = field(default_factory=lambda: {'l': 0, 'v': 0})
    fuera: set = field(default_factory=set)         # jids expulsados o lesionados
    cambios: dict = field(default_factory=lambda: {'l': 0, 'v': 0})
    notas: dict = field(default_factory=dict)       # deltas acumulados por jid (sin la base)
    goles: dict = field(default_factory=dict)
    asist: dict = field(default_factory=dict)
    entrada: dict = field(default_factory=dict)     # jid -> minuto en que entró (0 = titular)
    posesion: dict = field(default_factory=dict)    # minuto -> % del local (posesion.py)
    extra_lesion: set = field(default_factory=set)  # lados que ya gastaron el cambio extra por lesión
    peligro: dict = field(default_factory=dict)     # lado -> calidad de sus ataques este minuto, según quién tiene la pelota
    salida: dict = field(default_factory=dict)      # jid -> minuto en que salió
    incidencias: list = field(default_factory=list)
    posicion: dict = field(default_factory=dict)    # jid -> 'POR'/'DEF'/'MED'/'DEL'
    lado_jugador: dict = field(default_factory=dict)
    jugadores: dict = field(default_factory=dict)   # clave -> objeto Jugador
    objetivo_cambios: dict = field(default_factory=dict)   # lado -> cambios que hará la IA
    fin: int = 90                                   # v4.4.0: último minuto (90 + adición)
    fin_90: int = 90                                # si hubo prórroga, el minuto en que acabaron los 90 (con adición)
    puestos: dict = field(default_factory=dict)     # jid -> puesto que ocupa en la cancha
    factor_tarjetas: float = 1.0                    # v0.4.23.0: tono agresivo en la prensa (1.0 = sin tensión)
    bonos: dict = field(default_factory=dict)       # caché del bono de estilo; se vacía si cambia la cancha

    # incidentes del partido (incidentes_partido.py)
    incidentes_usados: set = field(default_factory=set)
    efectos: list = field(default_factory=list)     # (lado, 'ataque'|'defensa', factor, último minuto)
    energia: dict = field(default_factory=dict)     # jid -> energía ganada o perdida en el partido
    moral: dict = field(default_factory=dict)       # jid -> moral que se escribe al cierre
    envion: dict = field(default_factory=dict)      # lado -> (factor de ataque, último minuto)
    atajadas: dict = field(default_factory=dict)    # jid del arquero -> atajadas
    ambiente: object = None                         # ambiente.Ambiente (árbitro y clima) o None
    estilos: dict = field(default_factory=dict)     # lado -> estilo cambiado SOLO para este partido
    reacciones: set = field(default_factory=set)    # (lado, qué) que la IA ya hizo
    planes: dict = field(default_factory=dict)      # lado -> órdenes cambiadas SOLO para este partido (ordenes.py)
    lujos: dict = field(default_factory=dict)       # jid -> (lujos que salieron, que no) (fantasia.py)
    lujos_vistos: set = field(default_factory=set)  # para no repetir el mismo truco en el partido
    capitanes: dict = field(default_factory=dict)   # lado -> su capitán (capitan.py); el bono vale mientras esté en la cancha

    @property
    def prorroga(self) -> bool:
        return RJ.en_prorroga(self.fin)

    @property
    def tope_cambios(self) -> int:
        return MAX_CAMBIOS + self.prorroga

    def tope(self, lado: str) -> int:
        """Los cambios de ese equipo, contando el extra por lesión si ya lo gastó."""
        return self.tope_cambios + (lado in self.extra_lesion)

    @property
    def tope_usuario(self) -> int:
        """El del equipo que diriges (el que no cambia solo)."""
        return self.tope(next((l for l, solo in self.auto_cambios.items() if not solo), 'l'))

    def puede_relevar(self, lado: str, hechos: Optional[int] = None) -> bool:
        """¿Puede entrar alguien por un lesionado? Sin cambios, cada equipo tiene uno extra por partido, solo para eso."""
        hechos = self.cambios.get(lado, 0) if hechos is None else hechos
        return hechos < self.tope(lado) or lado not in self.extra_lesion

    def transcurrido(self, minuto) -> int:
        """Minutos de juego hasta `minuto`: en la prórroga cuenta también la adición de los 90."""
        return self.fin_90 + int(minuto) - RJ.INICIO if RJ.en_prorroga(minuto) else int(minuto or 0)

    def a_la_prorroga(self) -> None:
        """Empieza la media hora extra. Los empujones que seguían vivos conservan lo que les quedaba."""
        self.fin_90, self.fin = self.fin, RJ.sortear_fin()

        def pasa(ultimo: int) -> int:
            return RJ.INICIO + ultimo - self.fin_90 if self.fin_90 < ultimo < RJ.INICIO else ultimo
        self.efectos = [(*ef[:3], pasa(ef[3])) for ef in self.efectos]
        self.envion = {lado: (factor, pasa(ultimo)) for lado, (factor, ultimo) in self.envion.items()}

    def lesionado_sin_relevo(self, lado: str):
        """Un lesionado al que nadie reemplazó (ya no quedaban cambios), o None. Los expulsados no cuentan."""
        if len(self.en_cancha.get(lado, [])) + self.expulsados.get(lado, 0) >= 11:
            return None
        return next((self.jugadores[i['jugador_id']] for i in reversed(self.incidencias)
                     if i['tipo'] == 'lesion' and self.lado_jugador.get(i['jugador_id']) == lado), None)

    def copia(self) -> 'EstadoPartido':
        """Copia independiente (listas/dicts nuevos; los Jugador son los mismos objetos)."""
        return EstadoPartido(
            en_cancha={k: list(v) for k, v in self.en_cancha.items()},
            auto_cambios=dict(self.auto_cambios), ids_equipo=dict(self.ids_equipo),
            amarillas=dict(self.amarillas), expulsados=dict(self.expulsados), fuera=set(self.fuera),
            cambios=dict(self.cambios), notas=dict(self.notas), goles=dict(self.goles),
            asist=dict(self.asist), entrada=dict(self.entrada), puestos=dict(self.puestos), salida=dict(self.salida),
            incidencias=[dict(i) for i in self.incidencias], posicion=dict(self.posicion),
            lado_jugador=dict(self.lado_jugador), jugadores=dict(self.jugadores),
            objetivo_cambios=dict(self.objetivo_cambios), fin=self.fin, fin_90=self.fin_90, factor_tarjetas=self.factor_tarjetas,
            incidentes_usados=set(self.incidentes_usados), efectos=list(self.efectos),
            energia=dict(self.energia), moral=dict(self.moral),
            envion=dict(self.envion), atajadas=dict(self.atajadas), ambiente=self.ambiente,
            posesion=dict(self.posesion), extra_lesion=set(self.extra_lesion), estilos=dict(self.estilos), reacciones=set(self.reacciones),
            planes={k: dict(v) for k, v in self.planes.items()}, capitanes=dict(self.capitanes), lujos=dict(self.lujos),
            lujos_vistos=set(self.lujos_vistos))

    def lado_de_equipo(self, equipo_id) -> Optional[str]:
        for lado, eid in self.ids_equipo.items():
            if eid == equipo_id:
                return lado
        return None


def clave(j):
    """Clave de un jugador dentro del partido (None si no hay jugador)."""
    return None if j is None else id(j)


def _registrar(ctx: EstadoPartido, lado: str, j, minuto: int) -> None:
    jid = clave(j)
    ctx.jugadores[jid] = j
    ctx.entrada.setdefault(jid, minuto)
    ctx.posicion[jid] = getattr(j, 'posicion', 'MED')
    ctx.lado_jugador[jid] = lado


def nuevo_estado(local, visitante, once_l: list, once_v: list, auto_l: bool = True,
                 auto_v: bool = True) -> EstadoPartido:
    ctx = EstadoPartido(en_cancha={'l': list(once_l), 'v': list(once_v)},
                        auto_cambios={'l': auto_l, 'v': auto_v},
                        ids_equipo={'l': getattr(local, 'id', None), 'v': getattr(visitante, 'id', None)})
    for lado in ('l', 'v'):
        for j in ctx.en_cancha[lado]:
            _registrar(ctx, lado, j, 0)
    for lado, eq in (('l', local), ('v', visitante)):
        _ubicar(ctx, eq, ctx.en_cancha[lado])
        ctx.capitanes[lado] = del_partido(eq, ctx.en_cancha[lado])
    return ctx


def _ubicar(ctx: EstadoPartido, equipo, once: list) -> None:
    """El slot k del once ocupa el puesto k de su formación."""
    formacion = getattr(getattr(equipo, 'alineacion_activa', None), 'formacion', None) or '4-3-3'
    for j, puesto in zip(once, puestos_detalle(formacion)):
        ctx.puestos[clave(j)] = puesto
    ctx.bonos.clear()


def _sumar(ctx: EstadoPartido, jid, clave: str) -> None:
    if jid is not None:
        ctx.notas[jid] = ctx.notas.get(jid, 0.0) + DELTA_NOTA[clave]


def _sacar(ctx: EstadoPartido, lado: str, jid, minuto: int) -> None:
    ctx.bonos.clear()
    ctx.en_cancha[lado] = [j for j in ctx.en_cancha[lado] if clave(j) != jid]
    ctx.salida[jid] = minuto


def aplicar_evento(ctx: EstadoPartido, ev: dict) -> None:
    """Aplica UN evento al estado. Eventos sin efecto (caotico, mentalidad, falta) no hacen nada."""
    try:
        t = ev.get('tipo')
        jid = clave(ev.get('jugador'))
        m = int(ev.get('minuto', 0) or 0)
        lado = ev.get('lado') or ctx.lado_de_equipo(ev.get('equipo_id'))
        if ev.get('lujo'):
            from alpha_football import fantasia
            fantasia.aplicar(ctx, ev, m)
        if t == 'gol':
            ctx.goles[jid] = ctx.goles.get(jid, 0) + 1
            _sumar(ctx, jid, 'gol')
            if ev.get('asistente') is not None:
                a = clave(ev['asistente'])
                ctx.asist[a] = ctx.asist.get(a, 0) + 1
                _sumar(ctx, a, 'asistencia')
            _sumar(ctx, clave(ev.get('defensor')), 'batido')
            _sumar(ctx, clave(ev.get('portero')), 'batido')
            if ev.get('envion') and lado in ('l', 'v'):
                nuevo = tuple(ev['envion'])      # no se acumula: queda el más fuerte que siga vivo
                actual = ctx.envion.get(lado)
                if not actual or actual[1] < m or nuevo[0] >= actual[0]:
                    ctx.envion[lado] = nuevo
            if lado in ('l', 'v'):
                for lado_j, signo in ((lado, 1), ('v' if lado == 'l' else 'l', -1)):
                    for j in ctx.en_cancha.get(lado_j, []):
                        k = clave(j)
                        ctx.notas[k] = ctx.notas.get(k, 0.0) + signo * GOL_EQUIPO
        elif t in ('tiro', 'ocasion', 'atajada', 'defensa', 'penal_fallado', 'amarilla'):
            _sumar(ctx, jid, t)
            if t == 'atajada':
                ctx.atajadas[jid] = ctx.atajadas.get(jid, 0) + 1
            if t == 'amarilla':
                ctx.amarillas[jid] = ctx.amarillas.get(jid, 0) + 1
        elif t == 'roja':
            _sumar(ctx, jid, 'roja')
            ctx.fuera.add(jid)
            ctx.expulsados[lado] = ctx.expulsados.get(lado, 0) + 1
            _sacar(ctx, lado, jid, m)
            ctx.incidencias.append({'tipo': 'sancion', 'jugador_id': jid, 'partidos': int(ev.get('partidos', 1))})
        elif t == 'lesion':
            ctx.fuera.add(jid)
            _sacar(ctx, lado, jid, m)
            ctx.incidencias.append({'tipo': 'lesion', 'jugador_id': jid, 'dias': int(ev.get('dias', 7))})
        elif t == 'incidente':
            ctx.incidentes_usados.add(ev.get('incidente'))
            for ef in ev.get('efectos', ()):
                k = ef['tipo']
                if k in ('ataque', 'defensa'):
                    ctx.efectos.append((ef['lado'], k, ef['factor'], m + ef['duracion']))
                elif k in ('energia', 'moral'):
                    suma = ctx.energia if k == 'energia' else ctx.moral
                    for j in ef['objetivos']:
                        suma[clave(j)] = suma.get(clave(j), 0) + ef['valor']
                elif k == 'descuento':
                    ctx.fin = max(ctx.fin, min(RJ.fin_reglamentario(ctx.fin) + MAX_ADICION, ctx.fin + ef['minutos']))
        elif t == 'estilo':
            ctx.estilos[lado] = ev['estilo']
            ctx.bonos.clear()
        elif t == 'plan':
            ctx.planes[lado] = {**ctx.planes.get(lado, {}), **ev['cambio']}
            ctx.bonos.clear()
        elif t == 'cambio':
            if ev.get('reaccion'):
                ctx.reacciones.add((lado, ev['reaccion']))
            sale = clave(ev.get('sale'))
            entra = ev.get('entra')
            if sale is not None and sale not in ctx.fuera:
                _sacar(ctx, lado, sale, m)
            if entra is not None:
                # entra al puesto del que sale (en un cambio por lesión viene en 'sale_obj')
                viejo = sale if sale is not None else clave(ev.get('sale_obj'))
                if viejo in ctx.puestos:
                    ctx.puestos[clave(entra)] = ctx.puestos[viejo]
                if ev.get('puesto'):      # cambio de formación: entra a otro puesto
                    ctx.puestos[clave(entra)] = ev['puesto']
                ctx.bonos.clear()
                ctx.en_cancha[lado].append(entra)
                _registrar(ctx, lado, entra, m)
            ctx.cambios[lado] = ctx.cambios.get(lado, 0) + 1
            if ev.get('extra'):
                ctx.extra_lesion.add(lado)
    except Exception as e:
        logger.error(f"aplicar_evento: evento inválido {ev.get('tipo')}: {e}")


_CACHE_BAJAS: dict = {}


def mult_bajas(en_cancha: list, formacion: str) -> tuple:
    """
    (prob, atk, def) de un equipo con menos de 11. Los huecos son las líneas con menos
    jugadores (por posición natural) que las cuotas de la formación: si echan a un DEF y
    entra un DEF por un DEL, el hueco pasa al ataque. Si hay más líneas incompletas que
    bajas (once desbalanceado), el castigo de las bajas se reparte entre ellas.
    """
    menos = 11 - len(en_cancha)
    if menos <= 0:
        return (1.0, 1.0, 1.0)
    try:
        conteo: dict = {}
        for j in en_cancha:
            p = getattr(j, 'posicion', 'MED')
            p = p if p in MULT_HUECO else 'MED'
            conteo[p] = conteo.get(p, 0) + 1
        clave_c = (formacion, tuple(sorted(conteo.items())), tuple(MULT_HUECO.values()))
        if clave_c in _CACHE_BAJAS:            # se llama cada minuto: el motor no se vuelve lento
            return _CACHE_BAJAS[clave_c]
        from alpha_football.formaciones import cuotas
        huecos = {p: max(0, n - conteo.get(p, 0)) for p, n in cuotas(formacion).items()}
        escala = menos / sum(huecos.values())       # las cuotas suman 11 → suma >= menos
        res = [1.0, 1.0, 1.0]
        for p, h in huecos.items():
            for k, m in enumerate(MULT_HUECO[p]):
                res[k] *= m ** (h * escala)
        _CACHE_BAJAS[clave_c] = tuple(res)
        return _CACHE_BAJAS[clave_c]
    except Exception as e:
        logger.error(f"mult_bajas: {e}")
        return (0.9 ** menos, 0.85 ** menos, 0.85 ** menos)


def minutos_jugados(ctx: EstadoPartido, fin: Optional[int] = None) -> dict:
    """{clave: minutos en cancha} de todos los que jugaron (titulares y los que entraron)."""
    fin = int(getattr(ctx, 'fin', 90) or 90) if fin is None else fin   # v4.4.0: incluye la adición
    return {jid: max(0, ctx.transcurrido(ctx.salida.get(jid, fin)) - ctx.transcurrido(ent)) for jid, ent in ctx.entrada.items()}


def nota_en_vivo(ctx: EstadoPartido, jid) -> float:
    """Nota durante el partido: base + eventos (sin resultado ni ruido)."""
    return round(NOTA_BASE + ctx.notas.get(jid, 0.0), 1)


def notas_finales(ctx: EstadoPartido, goles_l: int, goles_v: int, rng=None) -> dict:
    """Nota final de cada jugador que pisó la cancha, en [3.0, 10.0]."""
    azar = rng or random.Random()
    out = {}
    for jid, mm in minutos_jugados(ctx).items():
        if mm <= 0 and jid not in ctx.fuera:
            continue
        lado = ctx.lado_jugador.get(jid, 'l')
        gf, gc = (goles_l, goles_v) if lado == 'l' else (goles_v, goles_l)
        n = NOTA_BASE + ctx.notas.get(jid, 0.0)
        n += BONO_RESULTADO['G' if gf > gc else 'P' if gf < gc else 'E']
        if gc == 0 and ctx.posicion.get(jid) in ('DEF', 'POR') and mm >= 60:
            n += BONO_VALLA
        n += azar.uniform(-RUIDO, RUIDO)
        out[jid] = max(3.0, min(10.0, round(n, 1)))
    return out


def resincronizar_user(ctx: EstadoPartido, lado: str, once: list, minuto: int, equipo=None) -> tuple:
    """
    v4.0.0: el lado del user en vivo toma su once de la alineación (el menú táctico hace los
    cambios ahí). Quien ya no está sale en `minuto`; quien aparece entra en `minuto`; los que
    están en `fuera` (expulsados/lesionados) nunca vuelven. Devuelve (salen, entran).
    """
    nuevos = [j for j in once if clave(j) not in ctx.fuera]
    claves_nuevas = {clave(j) for j in nuevos}
    claves_antes = {clave(j) for j in ctx.en_cancha[lado]}
    salen = [j for j in ctx.en_cancha[lado] if clave(j) not in claves_nuevas]
    entran = [j for j in nuevos if clave(j) not in claves_antes]
    for j in salen:
        ctx.salida[clave(j)] = minuto
    for j in entran:
        ctx.salida.pop(clave(j), None)
        if clave(j) not in ctx.entrada:
            _registrar(ctx, lado, j, minuto)
    ctx.en_cancha[lado] = nuevos
    if equipo is not None:   # puestos según el orden actual del once (cambios de puesto)
        _ubicar(ctx, equipo, once)
    return salen, entran


def minutos_por_id(ctx: EstadoPartido, lado: str) -> dict:
    """{jugador.id: minutos} de un lado (los ids son únicos dentro de un equipo)."""
    return {getattr(ctx.jugadores[k], 'id', None): m for k, m in minutos_jugados(ctx).items()
            if ctx.lado_jugador.get(k) == lado}


def puestos_por_id(ctx: EstadoPartido, lado: str) -> dict:
    """{jugador.id: puesto que ocupó} de los de un lado que jugaron."""
    return {getattr(j, 'id', None): ctx.puestos[k] for k, j in ctx.jugadores.items()
            if ctx.lado_jugador.get(k) == lado and k in ctx.puestos}


def incidencias_de(ctx: EstadoPartido, lado: str, equipo=None) -> list:
    """Incidencias (lesión/sanción) de un lado, con el objeto jugador en 'jugador', más una
    'amarilla' por cada amonestado que terminó el partido (la doble amarilla ya es roja y no suma
    a la acumulación: sanciones.py)."""
    out = [dict(i, jugador=ctx.jugadores.get(i['jugador_id'])) for i in ctx.incidencias
           if ctx.lado_jugador.get(i['jugador_id']) == lado]
    expulsados = {i['jugador_id'] for i in ctx.incidencias if i.get('tipo') == 'sancion'}
    for k, n in ctx.amarillas.items():
        if n > 0 and k not in expulsados and ctx.lado_jugador.get(k) == lado:
            out.append({'tipo': 'amarilla', 'jugador_id': k, 'partidos': 0, 'jugador': ctx.jugadores.get(k)})
    for tipo, suma in (('energia', ctx.energia), ('moral', ctx.moral)):
        out += [{'tipo': tipo, 'jugador_id': k, 'valor': v, 'jugador': ctx.jugadores.get(k)}
                for k, v in suma.items() if v and ctx.lado_jugador.get(k) == lado]
    # Lo que cansaron de más (o de menos) el clima, la presión, el papel y la marca: energia.cerrar_partido solo sabe del estilo
    from alpha_football.energia import gasto_por_minuto
    from alpha_football.engine import gasto_de_lado
    from alpha_football.estilos import factor_gasto_estilo
    if equipo is not None:
        mult, base = gasto_de_lado(ctx, lado, equipo), factor_gasto_estilo(getattr(equipo, 'estilo_dt', ''))
    else:
        gasto = ctx.ambiente.gasto[lado] if ctx.ambiente is not None else 1.0
        mult, base = (lambda _j: gasto), 1.0
    for k, m in minutos_jugados(ctx).items():
        j = ctx.jugadores.get(k)
        if m > 0 and j is not None and ctx.lado_jugador.get(k) == lado and abs(mult(j) - base) > 1e-6:
            out.append({'tipo': 'energia', 'jugador_id': k, 'jugador': j, 'valor': -gasto_por_minuto(j) * (mult(j) - base) * m})
    return out


def stats_de_equipo(ctx: EstadoPartido, notas: dict, lado: str) -> dict:
    """
    v4.0.0: lo que pasó en el partido para un lado, por clave de jugador (lo usa el desarrollo):
    jugaron (claves), goles, asist, notas, minutos, amarillas, rojas y lesiones.
    """
    mins = minutos_jugados(ctx)
    propias = [k for k, ld in ctx.lado_jugador.items() if ld == lado]
    jugaron = [k for k in propias if mins.get(k, 0) > 0 or k in ctx.fuera]
    inc = {i['jugador_id']: i['tipo'] for i in ctx.incidencias}
    return {'jugaron': jugaron,
            'goles': {k: ctx.goles.get(k, 0) for k in jugaron},
            'asist': {k: ctx.asist.get(k, 0) for k in jugaron},
            'lujos': {k: ctx.lujos.get(k, (0, 0))[0] for k in jugaron},
            'notas': {k: notas[k] for k in jugaron if k in notas},
            'minutos': {k: mins.get(k, 0) for k in jugaron},
            'amarillas': {k: ctx.amarillas.get(k, 0) for k in jugaron},
            'roja': {k for k in jugaron if inc.get(k) == 'sancion'},
            'lesion': {k for k in jugaron if inc.get(k) == 'lesion'}}
