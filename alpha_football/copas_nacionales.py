# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Copas nacionales
Cada país tiene su copa de eliminación directa entre los clubes de 1ª y 2ª, a partido único.
- Ronda previa solo para ajustar a potencia de 2 (exentos los de mejor cartel), luego octavos, cuartos...
- Juega de local el de menor división (o menor media); la final es en cancha neutral. Empate = penales.
- Las fechas caen entre jornadas que no usan ni la Champions ni la Libertadores.
- Tu partido va por el mismo camino que un partido de copa internacional (competiciones.partido_pendiente_user);
  todos los demás se resuelven con un marcador barato por media (sin engine).

Estado (serializable): datos_carrera['copas_nac'][liga_id] = {'temporada', 'anio'?, 'pais', 'clubes': {nombre:
[división, media]}, 'fechas_jornada', 'cuadro', 'rondas': [{'nombre', 'partidos'}], 'campeon'}. Sin UI.
"""
from __future__ import annotations

import logging
import math
import random
from datetime import date
from typing import Optional

from alpha_football import competiciones as CP
from alpha_football.paises import ECONOMIA, TIPOS_LIGA, calendario_de, nombre_copa, pais_de

logger = logging.getLogger(__name__)

TIPO = 'nacional'
NOMBRE_RONDA = {2: 'Final', 4: 'Semifinal', 8: 'Cuartos', 16: 'Octavos', 32: 'Dieciseisavos'}
PREVIA = 'Ronda previa'
INTERNACIONAL = {'europa': 'champions', 'sudamerica': 'libertadores'}
ORDEN_FASES = [PREVIA, 'Dieciseisavos', 'Octavos', 'Cuartos', 'Semifinal', 'Finalista', 'Campeón']
# Premios como fracción del presupuesto del club más rico de la 1ª del país
PREMIO_RONDA = 0.003          # por ronda ganada, multiplicado por el número de la ronda
PREMIO_CAMPEON = 0.04
PREMIO_FINALISTA = 0.01
MORAL_CAMPEON = 20


def nombre(pais: str) -> str:
    """Nombre de la copa del país: el del editor si existe."""
    return nombre_copa(f"nac_{pais}")


def _mm(monto: int) -> str:
    return f"${monto / 1_000_000:.1f}M"


def _redondo(monto: float) -> int:
    return int(round(monto / 100_000.0)) * 100_000


def premio_ronda(pais: str, ronda: int) -> int:
    """Lo que cobra quien gana la ronda `ronda` (0 = la primera); la final paga aparte."""
    return max(100_000, _redondo(_base(pais) * PREMIO_RONDA * (ronda + 1)))


def premio_campeon(pais: str) -> int:
    return max(200_000, _redondo(_base(pais) * PREMIO_CAMPEON))


def premio_finalista(pais: str) -> int:
    return max(100_000, _redondo(_base(pais) * PREMIO_FINALISTA))


def _base(pais: str) -> int:
    return int(ECONOMIA.get(pais, {}).get('presupuesto', ((0, 10),))[0][1]) * 1_000_000


# --- estado ───────────────────────────────────────────────────────────────────

def copas(estado: dict) -> dict:
    """{liga_id: copa} guardadas (sin crear nada)."""
    d = (estado.get('datos_carrera') or {}).get('copas_nac')
    return d if isinstance(d, dict) else {}


def copa(estado: dict, pais: str) -> Optional[dict]:
    c = copas(estado).get(pais)
    return c if isinstance(c, dict) and not c.get('omitida') else None


def historial(estado: dict) -> list:
    return (estado.get('datos_carrera') or {}).get('copas_nac_hist') or []


def titulos(estado: dict) -> list:
    """Copas nacionales que has ganado: [{'temporada', 'pais', 'club'}]."""
    return (estado.get('datos_carrera') or {}).get('titulos_copa_nacional') or []


def _user(estado: dict) -> str:
    return str(getattr(estado.get('mi_equipo'), 'nombre', '') or '')


def pais_user(estado: dict) -> str:
    return str(getattr(estado.get('liga'), 'tipo', '') or '')


def copa_user(estado: dict) -> Optional[dict]:
    """La copa en la que está tu club (None si no hay)."""
    user = _user(estado)
    if not user:
        return None
    for c in copas(estado).values():
        if isinstance(c, dict) and user in (c.get('clubes') or {}):
            return c
    return None


def _clubes(estado: dict, pais: str) -> dict:
    """{nombre: [división, media]} de la 1ª y la 2ª del país."""
    res: dict = {}
    liga = estado.get('liga')
    for div, mapa in ((1, 'primera_division'), (2, 'segunda_division')):
        lg = (estado.get(mapa) or {}).get(pais)
        if liga is not None and pais_user(estado) == pais and int(getattr(liga, 'division', 1) or 1) == div:
            lg = liga
        for eq in (getattr(lg, 'equipos', None) or []):
            res.setdefault(eq.nombre, [div, round(CP._ovr(eq), 1)])
    return res


def _marca_vigente(estado: dict, c, pais: str) -> bool:
    if not isinstance(c, dict):
        return False
    if CP._desfase(estado):
        from alpha_football import temporadas
        anio = temporadas.anio(estado, calendario_de(pais))
        if 'anio' not in c and c.get('temporada') == int(estado.get('temporada', 1) or 1):
            c['anio'] = anio                                   # creada antes de desfasarse los continentes
        return c.get('anio') == anio
    return c.get('temporada') == int(estado.get('temporada', 1) or 1)


def _elegir_fechas(estado: dict, cont: str, n: int, desde: int) -> Optional[list]:
    """n jornadas (la copa se juega tras cada una) repartidas, evitando las de la copa internacional."""
    J = CP._num_jornadas(estado)
    inter = INTERNACIONAL[cont]
    total = CP.N_FECHAS[inter]
    ocupadas = {CP.jornada_de_fecha(i, total, J) for i in range(total)}
    pool = [j for j in range(max(1, desde), J) if j not in ocupadas]
    if len(pool) < n:
        pool = list(range(max(1, desde), J))
    if len(pool) < n:
        return None
    if n == 1:
        return [pool[-1]]
    return [pool[int(i * (len(pool) - 1) / (n - 1) + 0.5)] for i in range(n)]


def _cartel(clubes: dict, nombre_club: str) -> tuple:
    div, ovr = clubes.get(nombre_club, (2, 0))
    return (-div, ovr)                                         # menor división y menor media = menos cartel


def _partido(c: dict, r: int, k: int, x: str, y: str, final: bool) -> dict:
    """Juega en casa el de menor cartel; en la final (cancha neutral) el local nominal es el mejor."""
    local, visitante = sorted((x, y), key=lambda n: _cartel(c['clubes'], n), reverse=final)
    return {'id': f"nac-{c['pais']}-{r}-{k}", 'local': local, 'visitante': visitante, 'gl': 0, 'gv': 0,
            'penales': None, 'jugado': False, 'ganador': None}


def _nueva(estado: dict, pais: str, rng) -> Optional[dict]:
    clubes = _clubes(estado, pais)
    if len(clubes) < 4:
        return None
    cont = calendario_de(pais)
    t = 2 ** int(math.log2(len(clubes)))
    previos = len(clubes) - t
    orden = sorted(clubes, key=lambda n: _cartel(clubes, n), reverse=True)
    exentos, resto = orden[:len(clubes) - 2 * previos], orden[len(clubes) - 2 * previos:]
    rng.shuffle(exentos)
    rng.shuffle(resto)
    c = {'pais': pais, 'temporada': int(estado.get('temporada', 1) or 1), 'clubes': clubes, 'campeon': None,
         'rondas': [], 'cuadro': []}
    if CP._desfase(estado):
        from alpha_football import temporadas
        c['anio'] = temporadas.anio(estado, cont)
    if previos:
        c['rondas'].append({'nombre': PREVIA, 'partidos': []})
        c['rondas'][0]['partidos'] = [_partido(c, 0, k, resto[2 * k], resto[2 * k + 1], False)
                                      for k in range(previos)]
    else:
        exentos = orden[:]
        rng.shuffle(exentos)
    # Cuadro principal: cada ganador de la previa espera a un exento; los que sobren se cruzan entre sí
    ex, previas = list(exentos), [{'previa': k} for k in range(previos)]
    llaves = []
    while ex and previas:
        llaves.append([ex.pop(), previas.pop()])
    sueltos = previas + ex
    llaves += [sueltos[i:i + 2] for i in range(0, len(sueltos) - 1, 2)]
    rng.shuffle(llaves)
    c['cuadro'] = [s for par in llaves for s in par]
    n = t
    while n >= 2:
        c['rondas'].append({'nombre': NOMBRE_RONDA.get(n, f"Ronda de {n}"), 'partidos': []})
        n //= 2
    jc = CP._jornada_copa(estado, INTERNACIONAL[cont])
    fechas = _elegir_fechas(estado, cont, len(c['rondas']), jc)
    if fechas is None:
        if pais == pais_user(estado):                          # partida a media temporada: ya no cabe
            return dict(c, omitida=True, rondas=[], clubes={})
        fechas = _elegir_fechas(estado, cont, len(c['rondas']), 1)
    c['fechas_jornada'] = fechas or [1] * len(c['rondas'])
    _llenar(c)
    return c


def asegurar(estado: dict, rng=None, forzar: bool = False, conts=None) -> None:
    """Crea las copas que falten o sean de otra temporada (partida vieja, temporada nueva). Con la liga ya
    terminada espera a la temporada siguiente. `conts` limita a 'europa' / 'sudamerica'."""
    try:
        liga, primeras = estado.get('liga'), estado.get('primera_division') or {}
        if liga is None or estado.get('mi_equipo') is None or not primeras:
            return
        guardadas = copas(estado)
        faltan = [p for p in TIPOS_LIGA if p in primeras and (conts is None or calendario_de(p) in conts)
                  and (forzar or not _marca_vigente(estado, guardadas.get(p), p))]
        if not faltan:
            return
        cal = getattr(liga, 'calendario', None) or []
        if not forzar and cal and all(x.jugado for x in cal):
            return
        rng = rng or random.Random()
        dc = estado.setdefault('datos_carrera', {})
        nuevas = dict(guardadas)
        for pais in faltan:
            try:
                c = _nueva(estado, pais, rng)
                if c is not None:
                    nuevas[pais] = c
            except Exception as e_p:
                logger.error(f"copas_nacionales: no se pudo armar la copa de {pais}: {e_p}", exc_info=True)
        dc['copas_nac'] = nuevas
        _anotar_fase_user(estado)
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudieron asegurar las copas: {e}", exc_info=True)


# --- el cuadro ────────────────────────────────────────────────────────────────

def _llenar(c: dict) -> None:
    """Arma los cruces de cada ronda en cuanto la anterior tiene todos sus ganadores."""
    rondas = c['rondas']
    primera = 1 if rondas and rondas[0]['nombre'] == PREVIA else 0
    for r in range(primera, len(rondas)):
        if rondas[r]['partidos']:
            continue
        if r == primera:
            previa = rondas[0]['partidos'] if primera else []
            clubes = [previa[s['previa']]['ganador'] if isinstance(s, dict) else s for s in c['cuadro']]
        else:
            clubes = [p['ganador'] for p in rondas[r - 1]['partidos']]
        if not clubes or not all(clubes):
            return
        final = len(clubes) == 2
        rondas[r]['partidos'] = [_partido(c, r, k, clubes[2 * k], clubes[2 * k + 1], final)
                                 for k in range(len(clubes) // 2)]


def _goles(rng, media: float) -> int:
    tope, k, p = math.exp(-media), 0, rng.random()
    while p > tope and k < 7:
        p *= rng.random()
        k += 1
    return k


def _simular(estado: dict, c: dict, r: int, p: dict, rng) -> None:
    """Marcador barato por media (sin engine): el local suma una pizca salvo en la final."""
    a, b = c['clubes'].get(p['local'], (2, 70))[1], c['clubes'].get(p['visitante'], (2, 70))[1]
    d = (a - b) / 12.0
    casa = 0.0 if r == len(c['rondas']) - 1 else 0.2
    ma, mb = max(.2, 1.2 + casa + d / 2), max(.2, 1.2 - d / 2)
    gl, gv = _goles(rng, ma), _goles(rng, mb)
    if prorroga := gl == gv:                 # media hora más, y si sigue igual, penales
        gl, gv = gl + _goles(rng, ma / 3), gv + _goles(rng, mb / 3)
    _cerrar_partido(estado, c, r, p, gl, gv, None, rng, prorroga)


def _cerrar_partido(estado: dict, c: dict, r: int, p: dict, gl: int, gv: int, penales: Optional[dict], rng,
                    prorroga: bool = False) -> None:
    p['gl'], p['gv'], p['jugado'], p['prorroga'] = int(gl), int(gv), True, bool(prorroga)
    if gl == gv:
        if not penales or penales.get('a') == penales.get('b'):
            a, b = CP.penales(c['clubes'].get(p['local'], (2, 70))[1], c['clubes'].get(p['visitante'], (2, 70))[1], rng)
            penales = {'a': a, 'b': b}
        p['penales'] = {'a': int(penales['a']), 'b': int(penales['b'])}
        p['ganador'] = p['local'] if p['penales']['a'] > p['penales']['b'] else p['visitante']
    else:
        p['ganador'] = p['local'] if gl > gv else p['visitante']
    final = r == len(c['rondas']) - 1
    if final:
        c['campeon'] = p['ganador']
    user = _user(estado)
    if user and user in (p['local'], p['visitante']):
        _premiar_user(estado, c, r, p, final)
    if final:
        _cerrar_copa(estado, c, p)


def marcador(p: dict) -> str:
    txt = f"{p.get('local')} {p.get('gl', 0)}-{p.get('gv', 0)} {p.get('visitante')}"
    pen = p.get('penales')
    return txt + (f" ({pen['a']}-{pen['b']} en penales)" if isinstance(pen, dict) else " (en la prórroga)" if p.get('prorroga') else "")


def _pagar(estado: dict, monto: int, concepto: str) -> None:
    mi = estado.get('mi_equipo')
    mi.balance = int(getattr(mi, 'balance', 0) or 0) + monto
    from alpha_football.finanzas import registrar
    registrar(estado, 'premios', monto, concepto=concepto)


def _premiar_user(estado: dict, c: dict, r: int, p: dict, final: bool) -> None:
    try:
        from alpha_football import correo as C
        pais, copa_n = c['pais'], nombre(c['pais'])
        ronda = c['rondas'][r]['nombre']
        gano = p['ganador'] == _user(estado)
        _anotar_fase_user(estado)
        monto = 0
        if gano:
            monto = premio_campeon(pais) if final else premio_ronda(pais, r)
        elif final:
            monto = premio_finalista(pais)
        if monto:
            _pagar(estado, monto, f"Premio de la {copa_n}: {'campeón' if gano and final else ronda}")
        if gano and not final:
            asunto, cuerpo = (f"{copa_n}: seguimos vivos",
                              f"Pasamos la {ronda.lower()} ({marcador(p)}). Ingresaron {_mm(monto)}.")
        elif gano:
            asunto, cuerpo = (f"¡Campeones de la {copa_n}!",
                              f"{marcador(p)}. La vitrina ya tiene inquilina y la caja {_mm(monto)} más.")
        else:
            asunto, cuerpo = (f"{copa_n}: hasta aquí llegamos",
                              f"Quedamos fuera en la {ronda.lower()} ({marcador(p)})."
                              + (f" Por ser finalistas ingresaron {_mm(monto)}." if monto else
                                 " El presidente dice que así nos concentramos en la liga."))
        C.enviar(estado, 'directiva', asunto, cuerpo, C.accion('copa_nacional_screen', "VER LA LLAVE"))
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudo premiar al DT: {e}", exc_info=True)


def _cerrar_copa(estado: dict, c: dict, p: dict) -> None:
    """Historial, caja del campeón de la IA, noticia y, si eres tú, título, moral, álbum y festejo."""
    pais, campeon = c['pais'], c['campeon']
    finalista = p['visitante'] if campeon == p['local'] else p['local']
    dc = estado.setdefault('datos_carrera', {})
    temporada = int(estado.get('temporada', 1) or 1)
    dc.setdefault('copas_nac_hist', []).append(
        {'temporada': temporada, 'anio': c.get('anio'), 'pais': pais, 'campeon': campeon,
         'finalista': finalista, 'marcador': marcador(p)})
    user = _user(estado)
    try:
        if campeon != user:
            eq = CP.equipo_por_nombre(estado, campeon)
            if eq is not None:
                eq.balance = int(getattr(eq, 'balance', 0) or 0) + premio_campeon(pais)
        if pais == pais_user(estado) or campeon == user:
            from alpha_football import capitan, noticias, noticias_gen
            noticias.publicar(estado, 'campeon', f"¡{campeon} gana la {nombre(pais)}!",
                              f"{marcador(p)}. {campeon} levanta la {nombre(pais)} y {finalista} mira el confeti "
                              "desde lejos." + capitan.frase_copa(estado, campeon) + noticias_gen._fiesta(estado, campeon),
                              importancia=5 if campeon == user else 3)
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudo cerrar la copa de {pais}: {e}", exc_info=True)
    if campeon != user:
        return
    dc.setdefault('titulos_copa_nacional', []).append({'temporada': temporada, 'pais': pais, 'club': user})
    dc['copa_nac_festejo'] = {'pais': pais, 'marcador': marcador(p), 'premio': premio_campeon(pais)}
    try:
        from alpha_football import vestuario
        vestuario.impulso_moral(estado, estado.get('mi_equipo'), MORAL_CAMPEON, 'titulo')
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudo subir la moral: {e}")
    from alpha_football import album
    album.anotar_titulo(estado, 'copa_nacional')


# --- avance ───────────────────────────────────────────────────────────────────

def _avanzar_copa(estado: dict, c: dict, rng, jornada: Optional[int], jugar_user: bool) -> None:
    """Juega en orden las rondas vencidas (`jornada` > su fecha; None = todas). Tu partido queda pendiente
    (salvo `jugar_user`) y las rondas siguientes lo esperan."""
    if c.get('omitida') or c.get('campeon'):
        return
    user = _user(estado)
    for r, ronda in enumerate(c['rondas']):
        if jornada is not None and not jornada > c['fechas_jornada'][r]:
            break
        _llenar(c)
        if not ronda['partidos']:
            break
        for p in ronda['partidos']:
            if p['jugado'] or (not jugar_user and user in (p['local'], p['visitante'])):
                continue
            _simular(estado, c, r, p, rng)
        _llenar(c)
        if not all(p['jugado'] for p in ronda['partidos']):
            break


def _anotar_fase_user(estado: dict) -> None:
    """La mejor fase de tu club en la temporada (para el objetivo de la directiva)."""
    try:
        fase = fase_user(estado)
        if not fase:
            return
        estado.setdefault('datos_carrera', {})['copa_nac_fase'] = {
            'temporada': int(estado.get('temporada', 1) or 1), 'fase': fase}
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudo anotar la fase: {e}")


def avanzar(estado: dict, rng=None) -> None:
    """Juega lo vencido de todas las copas (tras cada jornada y cada día)."""
    try:
        asegurar(estado)
        rng = rng or random.Random()
        jornadas: dict = {}
        for c in list(copas(estado).values()):
            cont = calendario_de(c.get('pais', ''))
            if cont not in jornadas:
                jornadas[cont] = CP._jornada_copa(estado, INTERNACIONAL[cont])
            _avanzar_copa(estado, c, rng, jornadas[cont], jugar_user=False)
        _anotar_fase_user(estado)
    except Exception as e:
        logger.error(f"copas_nacionales: error avanzando: {e}", exc_info=True)


def revisar_jornada(estado: dict) -> None:
    """Paso diario de dias.revisar_dia."""
    avanzar(estado)


def simular_todo(estado: dict, rng=None, conts=None) -> None:
    """Cierre de temporada: termina las copas, incluido tu partido si no lo jugaste."""
    try:
        asegurar(estado, conts=conts)
        rng = rng or random.Random()
        for c in list(copas(estado).values()):
            if conts is None or calendario_de(c.get('pais', '')) in conts:
                _avanzar_copa(estado, c, rng, None, jugar_user=True)
        _anotar_fase_user(estado)
    except Exception as e:
        logger.error(f"copas_nacionales: error cerrando las copas: {e}", exc_info=True)


# --- tu club ──────────────────────────────────────────────────────────────────

def partidos_user(estado: dict) -> list:
    """[(índice de ronda, partido)] de tu club en su copa, en orden."""
    c, user = copa_user(estado), _user(estado)
    if not c:
        return []
    return [(r, p) for r, ronda in enumerate(c['rondas']) for p in ronda['partidos']
            if user in (p['local'], p['visitante'])]


def fase_user(estado: dict) -> str:
    """Hasta dónde llegó tu club: la ronda en la que está, 'Finalista' o 'Campeón'; '' sin copa."""
    mios = partidos_user(estado)
    if not mios:                                           # exento de la previa: ya está en el cuadro principal
        c = copa_user(estado)
        if not c or not c['rondas']:
            return ''
        return next(x['nombre'] for x in c['rondas'] if x['nombre'] != PREVIA)
    c = copa_user(estado)
    r, p = mios[-1]
    if r == len(c['rondas']) - 1:
        return 'Campeón' if p['ganador'] == _user(estado) else 'Finalista'
    if p['ganador'] == _user(estado):
        return c['rondas'][r + 1]['nombre'] if r + 1 < len(c['rondas']) - 1 else 'Finalista'
    return c['rondas'][r]['nombre']


def eliminado(estado: dict) -> bool:
    user = _user(estado)
    return any(p['jugado'] and p['ganador'] != user for _r, p in partidos_user(estado))


def linea_user(estado: dict) -> str:
    """"Octavos vs X" / "eliminado en Cuartos" / "¡campeón!" / "subcampeón"."""
    c, user = copa_user(estado), _user(estado)
    if not c:
        return "sin copa esta temporada"
    if c.get('campeon') == user:
        return "¡campeón!"
    fase = fase_user(estado)
    if eliminado(estado):
        return "subcampeón" if fase == 'Finalista' else f"eliminado en {fase}"
    prox = next(((r, p) for r, p in partidos_user(estado) if not p['jugado']), None)
    if prox is None:
        return f"{fase}: esperando rival"
    r, p = prox
    rival = p['visitante'] if p['local'] == user else p['local']
    return f"{c['rondas'][r]['nombre']} vs {rival}"


def _clave(c: dict, r: int) -> str:
    return f"nac:{c['pais']}:{r}"


def fecha(estado: dict, r: int) -> Optional[date]:
    """Día de la ronda `r` de tu copa (respeta la reprogramación del calendario)."""
    try:
        from alpha_football import calendario as CAL
        c = copa_user(estado)
        if not c or not 0 <= r < len(c['fechas_jornada']):
            return None
        return (CAL._movido(estado, _clave(c, r))
                or CAL._copa_base(CAL._n(estado), CAL.continente(estado), CAL.anio(estado),
                                  f"nac-{c['pais']}", r, tuple(c['fechas_jornada'])))
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudo calcular la fecha de la ronda {r}: {e}")
        return None


def eventos_user(estado: dict) -> list:
    """Tus partidos de la copa nacional como eventos de calendario.eventos_user."""
    asegurar(estado)
    out, user, c = [], _user(estado), copa_user(estado)
    for r, p in partidos_user(estado):
        f = fecha(estado, r)
        if f is None:
            continue
        loc = p['local'] == user
        gf, gc = (p['gl'], p['gv']) if loc else (p['gv'], p['gl'])
        out.append({'clave': _clave(c, r), 'tipo': 'copa', 'num': r, 'fecha': f, 'jugado': p['jugado'],
                    'local': loc, 'rival': p['visitante'] if loc else p['local'],
                    'gf': gf if p['jugado'] else None, 'gc': gc if p['jugado'] else None, 'etiqueta': 'COPA'})
    return out


def pendiente_user(estado: dict) -> Optional[dict]:
    """Tu partido de copa nacional vencido, como partido de copa; None si no toca."""
    try:
        asegurar(estado)
        c = copa_user(estado)
        if not c or c.get('campeon') or eliminado(estado):
            return None
        jornada = CP._jornada_actual(estado)
        _avanzar_copa(estado, c, random.Random(), jornada, jugar_user=False)
        for r, p in partidos_user(estado):
            if not p['jugado'] and jornada > c['fechas_jornada'][r]:
                return dict(p, tipo=TIPO, fase=c['rondas'][r]['nombre'], fecha=r, pais=c['pais'], unico=True)
    except Exception as e:
        logger.error(f"copas_nacionales: error leyendo tu partido: {e}", exc_info=True)
    return None


def antes_que(estado: dict, internacional: Optional[dict]) -> Optional[dict]:
    """El que toca primero entre tu partido internacional pendiente y el de la copa nacional."""
    propio = pendiente_user(estado)
    if not propio:
        return internacional
    if not internacional:
        return propio
    try:
        from alpha_football import calendario as CAL
        fi = CAL.fecha_copa(estado, internacional['tipo'], internacional['fecha'])
        fn = fecha(estado, propio['fecha'])
        return propio if fi is None or (fn is not None and fn < fi) else internacional
    except Exception as e:
        logger.error(f"copas_nacionales: no se pudo ordenar las copas: {e}")
        return internacional


def registrar_resultado(estado: dict, partido_id: str, gl: int, gv: int, penales: Optional[dict] = None,
                        prorroga: bool = False) -> None:
    """Resultado de tu partido jugado en vivo. Un partido ya jugado no se pisa."""
    for c in copas(estado).values():
        for r, ronda in enumerate(c.get('rondas') or []):
            for p in ronda['partidos']:
                if p['id'] != partido_id:
                    continue
                if not p['jugado']:
                    _cerrar_partido(estado, c, r, p, gl, gv, penales, random.Random(), prorroga)
                    _llenar(c)
                    _anotar_fase_user(estado)
                return
    logger.warning(f"copas_nacionales: partido {partido_id} no encontrado")


def texto_pais(pais: str) -> str:
    return (pais_de(pais) or {}).get('nombre', pais)
