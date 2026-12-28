# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA VIDA DE LA CANTERA (lógica, sin pygame)
Todo lo que pasa entre una renovación y otra (las renovaciones siguen en cantera.py): quién es cada chico, cuánto se
sabe de su potencial, su plan y su mentor, el equipo juvenil (cantera_liga.py), los sucesos, la captación y qué fue de
los que salieron. Los chicos siguen en datos_carrera['cantera']; aquí solo va lo que se sabe de ellos.

datos_carrera['cantera_vida'] = {'club', 'dia', 'desde', 'chicos': {id: ficha}, 'liga', 'torneo', 'sucesos', 'usados',
                                 'programa': [fechas con suceso], 'captacion', 'diario': [...], 'n'}
datos_carrera['cantera_casa'] = {club: {'chicos': [registro...], 'titulos': [[temporada, cuál]...]}}
ficha: {'rasgos', 'origen', 'frase', 'saber' 0-1, 'azar' 0-1, 'animo' 0-100, 'foco', 'puesto', 'curso', 'mentor', 'junta',
        'avance', 'min', 'pj', 'g', 'notas', 'evo': [[media, desde, hasta]...], 'contrato', 'avisado'}

Sin planes, mentores ni decisiones el promedio de lo que suma un chico aquí es cero: crece lo de siempre.
"""
from __future__ import annotations

import logging
import random
from datetime import date, timedelta
from typing import Any, Optional

from alpha_football import cantera_liga as LJ
from alpha_football import posiciones as PS
from alpha_football.data import cantera_banco as B

logger = logging.getLogger(__name__)

MAX_MENTORES, MAX_CONTRATOS = 3, 3
EDAD_MENTOR = 27
CONTRATO_FRAC, CONTRATO_TEMPORADAS = .0015, 2
ANCHO_NIEBLA, ANCHO_MIN = 16, 2             # puntos de potencial que tapa la niebla: 16 menos el nivel medio de la red
PASO_ATRIBUTO = .2                          # un punto de un atributo es 0,2 de media
CRECE_NOTA, NOTA_MEDIA = .045, 6.65         # lo que mueve una nota (por encima o por debajo de la normal)
CRECE_FOCO = .035
CRECE_MENTOR = {'lider': .04, 'profesional': .05, 'normal': .02, 'mercenario': -.02, 'polemico': -.045}
AFINIDAD_FOCO = {'definicion': {'DEL': 1.2, 'MED': 1.0, 'DEF': .6, 'POR': .3}, 'tecnica': {'MED': 1.2, 'DEL': 1.1, 'DEF': .9, 'POR': .7},
                 'tactica': {'DEF': 1.2, 'MED': 1.1, 'DEL': .8, 'POR': 1.1}, 'fisico': {'POR': .9}, 'puesto': {'POR': 0}}
CURSO_FECHAS = 9                            # fechas con el foco «otro puesto» para aprenderlo
SUCESOS_POR_TEMPORADA = (4, 6)
VENCE_FECHAS = 3                            # un suceso sin atender se resuelve solo y no cambia nada
DIAS_PRUEBA, PROSPECTOS, ELIGES = 21, 6, 2
MAX_CASA, MAX_DIARIO, MAX_EVO = 60, 20, 48
CERCA_DEL_ONCE = 9                          # a esta distancia del once ya puede subir
CRECE_RASGO_MEDIO = sum(r[2] for r in B.RASGOS.values()) / len(B.RASGOS)


# ════════════════════════════════════════════════════════════ estado
def _dc(estado: dict) -> dict:
    return estado.setdefault('datos_carrera', {})


def _temporada(estado: dict) -> int:
    return int(estado.get('temporada', 1) or 1)


def _hoy(estado: dict) -> date:
    from alpha_football import temporada as T
    return T.fecha(estado)


def vida(estado: dict) -> Optional[dict]:
    """El cuaderno de la cantera de tu club (se crea si falta, está roto o cambiaste de club)."""
    mi = estado.get('mi_equipo')
    if mi is None:
        return None
    v = _dc(estado).get('cantera_vida')
    if not isinstance(v, dict) or v.get('club') != mi.nombre or not isinstance(v.get('chicos'), dict):
        v = _dc(estado)['cantera_vida'] = {'club': mi.nombre, 'dia': '', 'desde': _hoy(estado).isoformat(), 'chicos': {},
                                           'liga': None, 'torneo': None, 'sucesos': [], 'usados': [], 'programa': [],
                                           'captacion': None, 'diario': [], 'n': 0}
    return v


def _azar(estado: dict, v: dict) -> random.Random:
    """Un sorteo propio que no mueve el azar del resto del juego."""
    v['n'] = int(v.get('n', 0) or 0) + 1
    v.setdefault('semilla', random.randrange(1 << 30))
    return random.Random(f"{v['semilla']}|{v['club']}|{_temporada(estado)}|{v['n']}")


def _sortear_rasgos(az: random.Random) -> list:
    while True:
        dos = az.sample(sorted(B.RASGOS), 2)
        if not any(set(dos) == set(c) for c in B.CHOCAN):
            return dos


def ficha(estado: dict, j: Any) -> dict:
    """Lo que el club sabe de un chico. La primera vez se la inventa a partir de su id (siempre la misma)."""
    v = vida(estado) or {'chicos': {}}
    f = v['chicos'].get(str(j.id))
    if not isinstance(f, dict) or 'rasgos' not in f:
        az = random.Random(f"cantera|{j.id}|{j.apellido}")
        origen = az.choices(sorted(B.ORIGENES), weights=[B.ORIGENES[k][1] for k in sorted(B.ORIGENES)])[0]
        f = v['chicos'][str(j.id)] = {
            'rasgos': _sortear_rasgos(az), 'origen': origen, 'frase': az.randrange(len(B.ORIGENES[origen][2])), 'saber': .0,
            'azar': round(az.random(), 3), 'animo': 65, 'foco': 'libre', 'puesto': '', 'curso': 0, 'mentor': 0, 'junta': 0,
            'avance': 0.0, 'min': 0, 'pj': 0, 'g': 0, 'notas': [], 'evo': [], 'contrato': 0, 'avisado': False}
        f['evo'].append(_punto(estado, j, f))
    return f


def origen(f: dict) -> tuple:
    """(de dónde salió, la frase)."""
    nombre, _p, frases = B.ORIGENES.get(f.get('origen'), B.ORIGENES['barrio'])
    return nombre, frases[int(f.get('frase', 0) or 0) % len(frases)]


def media_exacta(j: Any) -> float:
    return (j.ataque + j.defensa + j.fisico + j.tecnica + j.mental) / 5


def _punto(estado: dict, j: Any, f: dict) -> list:
    a, b = _rango(estado, j, f)
    return [round(media_exacta(j), 1), a, b]


# ════════════════════════════════════════════════════════════ la niebla del potencial
def _red(estado: dict) -> float:
    """1 a 5: qué tan bien se mira a los chicos (academia y ojeadores)."""
    from alpha_football import ciudad
    try:
        return (ciudad.nivel(estado, 'academia') + ciudad.nivel(estado, 'ojeadores')) / 2
    except Exception as e:
        logger.error(f"cantera: no se pudo leer la ciudad deportiva: {e}")
        return 1.0


def _tapar(pot: int, ancho: float, corrido: float) -> tuple:
    w = max(0, round(ancho))
    a = max(40, pot - round(w * corrido))
    b = min(99, a + w)
    return min(a, pot), max(b, pot)


def _rango(estado: dict, j: Any, f: dict) -> tuple:
    ancho = max(ANCHO_MIN, (ANCHO_NIEBLA - _red(estado)) * (1 - min(1.0, float(f.get('saber', 0) or 0))))
    a, b = _tapar(int(getattr(j, 'potencial', 0) or 0), ancho, float(f.get('azar', .5)))
    return max(a, min(b, int(j.overall))), b


def rango(estado: dict, j: Any) -> tuple:
    """(desde, hasta): entre qué números creen tus formadores que está su potencial."""
    return _rango(estado, j, ficha(estado, j))


def texto_rango(estado: dict, j: Any) -> str:
    a, b = rango(estado, j)
    return f"{a} a {b}" if a != b else str(b)


def pot_texto(j: Any) -> str:
    """El potencial como lo ven las demás pantallas: un rango mientras el que subió de tu cantera siga siendo una apuesta."""
    pot = int(getattr(j, 'potencial', 0) or 0)
    datos = getattr(j, 'forma_datos', None)
    niebla = datos.get('niebla') if isinstance(datos, dict) else None
    if not pot or not isinstance(niebla, (list, tuple)) or len(niebla) != 2:
        return str(pot or '?')
    a, b = _tapar(pot, float(niebla[0]), float(niebla[1]))
    a = max(a, min(b, int(getattr(j, 'overall', 0) or 0)))
    return f"{a}-{b}" if a != b else str(b)


def pot_orden(j: Any) -> int:
    """Para ordenar sin chivar el número: el centro del rango."""
    t = pot_texto(j)
    if '-' in t:
        a, b = t.split('-')
        return (int(a) + int(b)) // 2
    return int(t) if t.isdigit() else 0


def _aclarar_mayores(estado: dict) -> None:
    """Cada fecha juvenil se sabe un poco más de los que ya subieron."""
    for j in getattr(estado.get('mi_equipo'), 'jugadores', None) or []:
        datos = getattr(j, 'forma_datos', None)
        if isinstance(datos, dict) and datos.get('niebla'):
            w = float(datos['niebla'][0]) - 1.2
            if w <= 1.5 or int(getattr(j, 'edad', 18) or 18) >= 23:
                datos.pop('niebla')
            else:
                datos['niebla'] = [round(w, 1), datos['niebla'][1]]


# ════════════════════════════════════════════════════════════ cómo está cada uno
def _nivel(estado: dict) -> int:
    from alpha_football.market import nivel_club
    return int(nivel_club(estado['mi_equipo']))


def listo(estado: dict, j: Any) -> bool:
    return int(j.edad) >= 16 and int(j.overall) >= _nivel(estado) - CERCA_DEL_ONCE


def nota_reciente(f: dict) -> float:
    n = [x for x in (f.get('notas') or [])[-4:]]
    return round(sum(n) / len(n), 1) if n else 0.0


def estado_de(estado: dict, j: Any, f: Optional[dict] = None) -> tuple:
    """(clave, texto): 'listo', 'racha', 'quemado', 'triste', 'casi' o 'verde'."""
    f = f or ficha(estado, j)
    if listo(estado, j):
        return 'listo', "Listo para subir"
    if f['animo'] < 32:
        return 'quemado', "A punto de irse"
    if nota_reciente(f) >= 7.4 and len(f['notas']) >= 3:
        return 'racha', "En racha"
    if f['animo'] < 46:
        return 'triste', "Desanimado"
    if int(j.overall) >= _nivel(estado) - CERCA_DEL_ONCE - 4:
        return 'casi', "Le falta poco"
    return 'verde', "En formación"


def _guardar(estado: dict, chicos: list) -> None:
    from alpha_football import cantera as K
    K._guardar(estado, chicos)


def _chicos(estado: dict) -> list:
    from alpha_football import cantera as K
    return K.cantera(estado)


def _buscar(estado: dict, ident: Any) -> tuple:
    """(lista, chico) con objetos que se pueden cambiar y volver a guardar."""
    lista = _chicos(estado)
    return lista, next((j for j in lista if j.id == int(ident or 0)), None)


# ════════════════════════════════════════════════════════════ plan y mentor
def puestos_posibles(j: Any) -> list:
    """Los puestos vecinos que podría aprender."""
    ya = [PS.puesto_de(j)] + PS.secundarios_de(j)
    if PS.puesto_de(j) == 'POR' or len(ya) > PS.MAX_SECUNDARIOS:
        return []
    return [p for p in PS.VECINOS[PS.puesto_de(j)] if p not in ya]


def poner_foco(estado: dict, ident: int, foco: str, puesto: str = '') -> bool:
    _l, j = _buscar(estado, ident)
    if j is None or foco not in B.FOCOS:
        return False
    f = ficha(estado, j)
    if foco == 'puesto':
        opciones = puestos_posibles(j)
        if not opciones:
            return False
        puesto = puesto if puesto in opciones else opciones[0]
        if puesto != f.get('puesto'):
            f['curso'] = 0
        f['puesto'] = puesto
    f['foco'] = foco
    return True


def mentores(estado: dict) -> list:
    """Los del primer equipo que pueden apadrinar: veteranos que siguen aquí, los de mejor ejemplo primero."""
    js = [j for j in getattr(estado.get('mi_equipo'), 'jugadores', None) or []
          if int(getattr(j, 'edad', 0) or 0) >= EDAD_MENTOR and not getattr(j, 'prestamo', None)]
    return sorted(js, key=lambda j: (-CRECE_MENTOR.get(j.personalidad, 0), -j.overall, j.id))


def mentor_de(estado: dict, f: dict) -> Any:
    ident = int(f.get('mentor', 0) or 0)
    return next((j for j in mentores(estado) if j.id == ident), None) if ident else None


def parejas(estado: dict) -> dict:
    """{id del mentor: id del chico}."""
    v = vida(estado)
    return {int(f['mentor']): int(k) for k, f in v['chicos'].items() if f.get('mentor')} if v else {}


def poner_mentor(estado: dict, ident: int, mentor: int) -> tuple:
    """(ok, mensaje). `mentor` = 0 lo quita."""
    _l, j = _buscar(estado, ident)
    if j is None:
        return False, "Ese chico ya no está."
    f = ficha(estado, j)
    if not mentor:
        f['mentor'], f['junta'] = 0, 0
        return True, f"{j.apellido} sigue sin padrino."
    m = next((x for x in mentores(estado) if x.id == int(mentor)), None)
    if m is None:
        return False, "Ese jugador no puede ser mentor."
    ya = parejas(estado)
    otro = ya.get(m.id)
    if otro is None and not f.get('mentor') and len(ya) >= MAX_MENTORES:
        return False, f"Ya hay {MAX_MENTORES} parejas. Separa una antes."
    if otro is not None and otro != j.id:
        vida(estado)['chicos'][str(otro)].update(mentor=0, junta=0)
    if f.get('mentor') != m.id:
        f['mentor'], f['junta'] = m.id, 0
    return True, f"{m.apellido} apadrina a {j.apellido}."


def quimica(m: Any, j: Any, f: dict) -> float:
    """Cuánto le suma (o le quita) ese mentor por fecha."""
    p, r = getattr(m, 'personalidad', 'normal'), set(f['rasgos'])
    x = CRECE_MENTOR.get(p, .02) + (.01 if m.posicion == j.posicion else 0)
    if r & {'perezoso', 'fiestero', 'tarde', 'celular', 'tragon'}:
        x += {'profesional': .02, 'lider': .01, 'polemico': -.025}.get(p, 0)
    if r & {'nervioso', 'casero', 'callado', 'cristal'}:
        x += {'lider': .02, 'polemico': -.015}.get(p, 0)
    if r & {'lider', 'guapo'} and p == 'lider':
        x -= .02                                    # dos gallos en el mismo corral
    return x


def texto_quimica(estado: dict, j: Any, f: dict) -> str:
    """Se sabe después de unas fechas juntos."""
    m = mentor_de(estado, f)
    if m is None:
        return "Sin mentor"
    if int(f.get('junta', 0) or 0) < 3:
        return "Se están conociendo"
    x = quimica(m, j, f)
    return "Uña y mugre" if x >= .05 else "Se entienden" if x >= .02 else "Ni fu ni fa" if x >= 0 else "Mala junta"


def _del_plan(estado: dict, j: Any, f: dict) -> float:
    from alpha_football import ciudad
    x, foco = 0.0, f.get('foco', 'libre')
    if foco not in ('libre', 'descanso'):
        x += (CRECE_FOCO * AFINIDAD_FOCO.get(foco, {}).get(j.posicion, 1.0) * (.85 + .05 * ciudad.nivel(estado, 'academia'))
              * (.5 if foco == 'puesto' else 1.0) * (1.25 if any(B.RASGOS[r][4] == foco for r in f['rasgos']) else 1.0))
    m = mentor_de(estado, f)
    if m is not None:
        f['junta'] = int(f.get('junta', 0) or 0) + 1
        x += quimica(m, j, f)
    elif f.get('mentor'):
        f['mentor'], f['junta'] = 0, 0              # se fue del club o lo cedieron
    return x


def empujar(j: Any, f: dict, d: float, az: random.Random) -> None:
    """Suma `d` de media (puede ser negativo) repartida en puntos sueltos de atributos: pesa más lo que trabaja."""
    from alpha_football.cantera import TOPE_MEDIA
    from alpha_football.desarrollo import ATRIBUTOS_BASE
    f['avance'] = float(f.get('avance', 0) or 0) + d
    suyos = B.FOCOS.get(f.get('foco'), B.FOCOS['libre'])[2]
    while abs(f['avance']) >= PASO_ATRIBUTO:
        sube = f['avance'] > 0
        f['avance'] += -PASO_ATRIBUTO if sube else PASO_ATRIBUTO
        if sube and (j.overall >= TOPE_MEDIA or j.overall >= int(j.potencial)):
            continue
        attr = az.choice(suyos) if sube and suyos and az.random() < .6 else az.choice(ATRIBUTOS_BASE)
        setattr(j, attr, max(20, min(99, getattr(j, attr) + (1 if sube else -1))))
        if attr == 'ataque' and sube:
            j.penales = min(99, int(j.penales or 60) + 1)
    f['avance'] = round(f['avance'], 3)


# ════════════════════════════════════════════════════════════ el día a día
def _correo(estado: dict, asunto: str, cuerpo: str) -> None:
    from alpha_football import correo as C
    C.enviar(estado, 'cantera', asunto, cuerpo, C.accion('cantera_screen', "VER CANTERA"))


def _tras_partido(estado: dict, chicos: list, p: dict, az: random.Random, efectos: bool = True) -> None:
    """Minutos, notas y goles de tu partido convertidos en lo que se sabe del chico, su ánimo y su desarrollo."""
    mira = .5 + .2 * _red(estado)
    for j in chicos:
        f = ficha(estado, j)
        m, nota = int(p['min'].get(j.id, 0)), p['notas'].get(j.id)
        f['min'] += m
        f['pj'] += 1 if m else 0
        f['g'] += sum(1 for _m, i in p['goles'] if i == j.id)
        if nota is not None:
            f['notas'] = (f['notas'] + [nota])[-12:]
        if not efectos:
            continue
        f['saber'] = round(min(1.0, f['saber'] + (.015 + .035 * m / 90) * mira), 3)
        plan = f.get('foco', 'libre')
        animo = f['animo'] + (65 - f['animo']) * .06 + ((nota - NOTA_MEDIA) * 2.5 if nota is not None else 0)
        animo += 7 if plan == 'descanso' else 0 if plan == 'libre' else -.8
        if f.get('mentor') and mentor_de(estado, f) is not None:
            animo += 25 * quimica(mentor_de(estado, f), j, f)
        f['animo'] = round(max(5, min(98, animo)), 1)
        d = (nota - NOTA_MEDIA) * CRECE_NOTA * m / 90 if nota is not None else 0
        d += sum(B.RASGOS[r][2] - CRECE_RASGO_MEDIO for r in f['rasgos'] if r in B.RASGOS) + _del_plan(estado, j, f)
        empujar(j, f, d, az)
        if plan == 'puesto' and f.get('puesto'):
            f['curso'] = int(f.get('curso', 0) or 0) + 1
            if f['curso'] >= CURSO_FECHAS and PS.aprender(j, f['puesto']):
                _anotar(estado, f"{j.nombre_completo} aprendió a jugar de {PS.PUESTOS[f['puesto']][0].lower()}.")
                f.update(foco='libre', puesto='', curso=0)
        f['evo'] = (f['evo'] + [_punto(estado, j, f)])[-MAX_EVO:]


def _anotar(estado: dict, texto: str) -> None:
    v = vida(estado)
    v['diario'] = ([[_temporada(estado), _hoy(estado).isoformat(), texto]] + list(v.get('diario') or []))[:MAX_DIARIO]


def _avisar_listos(estado: dict, chicos: list) -> None:
    for j in chicos:
        f = ficha(estado, j)
        if not f.get('avisado') and listo(estado, j):
            f['avisado'] = True
            _correo(estado, f"{j.nombre_completo} está listo",
                    f"{j.nombre_completo} ({PS.puesto_de(j)}, {j.edad} años, media {j.overall}) ya puede entrenar con los grandes "
                    "sin que lo confundan con el recogebolas. Puede subirlo, prestarlo para que juegue o esperar un poco más.")


def _abrir_temporada(estado: dict, v: dict, az: random.Random) -> None:
    v['liga'], v['torneo'] = LJ.nueva(estado, az), None
    v['programa'] = sorted(az.sample(range(1, LJ.RONDAS), az.randint(*SUCESOS_POR_TEMPORADA)))
    v['sucesos'] = []
    cap = v.get('captacion')
    if cap and cap.get('temporada') != _temporada(estado):
        v['captacion'] = None
    for f in v['chicos'].values():
        f.update(min=0, pj=0, g=0)


def _cerrar_liga(estado: dict, v: dict, avisar: bool) -> None:
    liga = v['liga']
    if liga.get('cerrada'):
        return
    liga['cerrada'] = True
    filas = LJ.tabla(liga)
    puesto = next(i for i, x in enumerate(filas) if x[0] == 0) + 1
    if puesto == 1:
        _titulo(estado, "Liga Juvenil", liga['temporada'])
    if avisar:
        gol = next((g for g in LJ.goleadores(liga, 40) if g[1] == 0), None)
        cuerpo = (f"Terminó la Liga Juvenil: quedamos {puesto}.º de {len(filas)}. "
                  + ("Los chicos dieron la vuelta olímpica en bicicleta. " if puesto == 1 else
                     f"Campeón, {liga['clubes'][filas[0][0]]}. "))
        if gol:
            cuerpo += f"Nuestro goleador fue {gol[0]}, con {gol[2]}."
        _correo(estado, "Campeones de la Liga Juvenil" if puesto == 1 else "Terminó la Liga Juvenil", cuerpo)


def _titulo(estado: dict, cual: str, temporada: int) -> None:
    _casa(estado)['titulos'].append([int(temporada), cual])


def _jugar_fecha(estado: dict, v: dict, efectos: bool, sucesos_nuevos: bool = True) -> None:
    az = _azar(estado, v)
    chicos = _chicos(estado)
    fichas = {j.id: ficha(estado, j) for j in chicos}
    n = v['liga']['ronda']
    mio = LJ.jugar_fecha(estado, v['liga'], chicos, fichas, az)
    if mio:
        _tras_partido(estado, chicos, mio, az, efectos)
    if efectos:
        _guardar(estado, chicos)
        v['sucesos'] = [s for s in v['sucesos'] if n < s['ronda'] + VENCE_FECHAS]
        if sucesos_nuevos and n in v.get('programa', []):
            _nuevo_suceso(estado, v, chicos, az)
        _aclarar_mayores(estado)
        _avisar_listos(estado, chicos)


def _jugar_torneo(estado: dict, v: dict, efectos: bool) -> None:
    az = _azar(estado, v)
    if v['torneo'] is None:
        v['torneo'] = LJ.torneo_nuevo(estado, az)
    chicos = _chicos(estado)
    fichas = {j.id: ficha(estado, j) for j in chicos}
    mio = LJ.jugar_fase(estado, v['torneo'], chicos, fichas, az)
    if mio:
        _tras_partido(estado, chicos, mio, az, efectos)
        if efectos:
            _guardar(estado, chicos)
    t = v['torneo']
    if t['campeon'] == 0:
        _titulo(estado, "Copa de los Pelados", t['temporada'])
    if not efectos or mio is None:
        return
    marcador = f"{mio['gf']}-{mio['gc']}" + (" y penales" if mio['penales'] else "")
    if t['campeon'] == 0:
        _correo(estado, "¡Campeones de la Copa de los Pelados!",
                f"Ganamos la final a {mio['rival']}: {marcador}. Hay una copa en la oficina y un chico durmiendo abrazado a ella. "
                "La final se puede ver completa en la pestaña Equipo juvenil.")
    elif not mio['gana']:
        _correo(estado, "Fin del camino en la Copa de los Pelados",
                f"Caímos con {mio['rival']} en {LJ.FASES[mio['fase']].lower()}: {marcador}. El partido quedó grabado, por si quiere sufrirlo otra vez.")


def _revisar_captacion(estado: dict, v: dict, hoy: date) -> None:
    cap = v.get('captacion')
    if cap and cap['estado'] == 'buscando' and hoy.isoformat() >= cap['dia']:
        cap['estado'], cap['chicos'] = 'prueba', _prospectos(estado, cap, _azar(estado, v))
        _correo(estado, "Día de pruebas en la cantera",
                f"Llegaron {len(cap['chicos'])} chicos con sus guayos y sus mamás. Hay cupo para {ELIGES}. Elija en la pestaña Captación "
                "antes de que se acabe el jugo.")


def revisar(estado: dict) -> None:
    """Pone al día la cantera hasta la fecha de hoy. Se llama cada día y tras cada jornada; si nada venció no hace nada."""
    v = vida(estado)
    if v is None or estado.get('liga') is None:
        return
    hoy, t = _hoy(estado), _temporada(estado)
    clave = f"{t}|{hoy.isoformat()}"
    if v.get('dia') == clave:
        return
    v['dia'] = clave
    vivos = {str(j.id) for j in _chicos(estado)}
    for k in [k for k in v['chicos'] if k not in vivos]:
        v['chicos'].pop(k)
    liga = v.get('liga')
    if not liga or liga.get('temporada') != t:
        if liga and liga.get('temporada') == t - 1:             # lo que quedó sin jugar de la temporada que cerró
            while liga['ronda'] < LJ.RONDAS:
                _jugar_fecha(estado, v, True, False)            # un suceso nuevo se borraría al abrir la siguiente
            _cerrar_liga(estado, v, True)
        _abrir_temporada(estado, v, _azar(estado, v))
        liga = v['liga']
    for i, d in enumerate(LJ.fechas(estado)):
        if d <= hoy and liga['ronda'] <= i:
            _jugar_fecha(estado, v, d.isoformat() >= v['desde'])       # lo de antes de abrir este cuaderno ya pasó
    if liga['ronda'] >= LJ.RONDAS:
        _cerrar_liga(estado, v, hoy.isoformat() > v['desde'])
    for i, d in enumerate(LJ.fechas_torneo(estado)):
        t_ = v['torneo'] or {'fase': 0, 'campeon': None}
        if d <= hoy and t_['fase'] <= i and t_['campeon'] is None:      # con pocos clubes se acaba antes
            _jugar_torneo(estado, v, d.isoformat() >= v['desde'])
    _revisar_captacion(estado, v, hoy)


# ════════════════════════════════════════════════════════════ dinero y contratos
def _ingresos(estado: dict) -> int:
    from alpha_football.finanzas import base_ingresos
    liga = estado.get('liga')
    return int(base_ingresos(estado['mi_equipo'], str(getattr(liga, 'tipo', '') or ''), int(getattr(liga, 'division', 1) or 1)))


def precio(estado: dict, fraccion: float) -> int:
    v = _ingresos(estado) * abs(fraccion)
    paso = 10_000 if v >= 100_000 else 1_000
    return max(1_000, int(round(v / paso)) * paso)


def _mover_caja(estado: dict, monto: int, concepto: str, clave: str = 'cantera') -> None:
    from alpha_football import finanzas as F
    mi = estado['mi_equipo']
    mi.balance = int(mi.balance) + int(monto)
    if clave == 'ventas':
        F.registrar(estado, 'ventas', monto, concepto=concepto)
    else:
        F.anotar_movimiento(estado, concepto, monto, clave)


def con_contrato(estado: dict, f: dict) -> bool:
    return int(f.get('contrato', 0) or 0) >= _temporada(estado)


def contratados(estado: dict) -> int:
    return sum(1 for f in (vida(estado) or {'chicos': {}})['chicos'].values() if con_contrato(estado, f))


def firmar_contrato(estado: dict, ident: int) -> tuple:
    """Contrato juvenil: casi no se va en las renovaciones. (ok, mensaje)."""
    _l, j = _buscar(estado, ident)
    if j is None:
        return False, "Ese chico ya no está."
    f = ficha(estado, j)
    if con_contrato(estado, f):
        return False, f"{j.apellido} ya tiene contrato hasta la temporada {f['contrato']}."
    if contratados(estado) >= MAX_CONTRATOS:
        return False, f"Solo hay {MAX_CONTRATOS} contratos juveniles. Elige bien."
    cuesta = precio(estado, CONTRATO_FRAC)
    if int(estado['mi_equipo'].balance) < cuesta:
        return False, "No hay plata en caja para ese contrato."
    _mover_caja(estado, -cuesta, f"Contrato juvenil: {j.nombre_completo}")
    f['contrato'] = _temporada(estado) + CONTRATO_TEMPORADAS
    f['animo'] = min(98, f['animo'] + 10)
    return True, f"{j.nombre_completo} firmó hasta la temporada {f['contrato']}."


def prob_salida(estado: dict, j: Any, base: float) -> float:
    """Cuánto le pesan el contrato y el ánimo a la hora de seguir o irse en una renovación."""
    try:
        f = ficha(estado, j)
        if con_contrato(estado, f):
            return base * .5
        return min(.9, base * 1.6) if f['animo'] < 35 else base
    except Exception as e:
        logger.error(f"cantera: no se pudo leer la ficha de {getattr(j, 'apellido', '?')}: {e}")
        return base


# ════════════════════════════════════════════════════════════ entradas y salidas
def _casa(estado: dict) -> dict:
    todas = _dc(estado).get('cantera_casa')
    if not isinstance(todas, dict):
        todas = _dc(estado)['cantera_casa'] = {}
    c = todas.get(estado['mi_equipo'].nombre)
    if not isinstance(c, dict) or not isinstance(c.get('chicos'), list) or not isinstance(c.get('titulos'), list):
        c = todas[estado['mi_equipo'].nombre] = {'chicos': [], 'titulos': []}
    return c


def _registrar(estado: dict, j: Any, como: str, club: str = '', plata: int = 0, f: Optional[dict] = None) -> dict:
    """Deja escrito en «De la casa» que salió de tu cantera."""
    lista = _casa(estado)['chicos']
    r = next((x for x in lista if x['id'] == j.id and x['apellido'] == j.apellido), None)
    if r is None:
        r = {'id': int(j.id), 'nombre': j.nombre, 'apellido': j.apellido, 'pos': PS.puesto_de(j), 'linea': j.posicion,
             'nac': str(j.nacionalidad or ''), 'edad': int(j.edad), 't': _temporada(estado), 'media': int(j.overall),
             'frase': origen(f)[1] if f else ''}
        if len(lista) >= MAX_CASA:                        # sobran: primero se olvidan los que nunca llegaron
            lista.remove(next((x for x in lista if x.get('como') in ('se_fue', 'liberado')), lista[0]))
        lista.append(r)
    r.update(como=como, club=club, plata=int(plata))
    return r


def al_subir(estado: dict, j: Any) -> None:
    """Sube al primer equipo: su potencial sigue con niebla unas fechas y su forma de ser pesa en el vestuario."""
    v = vida(estado)
    f = ficha(estado, j)
    a, b = _rango(estado, j, f)
    if b - a > 1:
        datos = j.forma_datos if isinstance(getattr(j, 'forma_datos', None), dict) else {}
        datos['niebla'] = [b - a, round((int(j.potencial) - a) / (b - a), 3)]
        j.forma_datos = datos
    if 'lider' in f['rasgos']:
        j.personalidad = 'lider'
    elif {'obrero', 'estudioso'} & set(f['rasgos']):
        j.personalidad = 'profesional'
    _registrar(estado, j, 'subio', f=f)
    from alpha_football import crecimiento
    crecimiento.mover(estado, 'cantera', 1, "Juveniles que subieron")
    v['chicos'].pop(str(j.id), None)
    v['sucesos'] = [s for s in v['sucesos'] if s['chico'] != j.id]


def al_salir(estado: dict, j: Any, como: str, club: str = '', plata: int = 0) -> None:
    v = vida(estado)
    _registrar(estado, j, como, club, plata, ficha(estado, j))
    v['chicos'].pop(str(j.id), None)
    v['sucesos'] = [s for s in v['sucesos'] if s['chico'] != j.id]


def tras_renovar(estado: dict, res: dict) -> None:
    """Después de cada renovación: la gráfica de los que siguen y la despedida de los que se van."""
    for j, _motivo in res['se_van']:
        al_salir(estado, j, 'se_fue')
    chicos = _chicos(estado)
    for j in chicos:
        f = ficha(estado, j)
        f['saber'] = round(min(1.0, f['saber'] + (.05 if len(f['evo']) > 1 else 0)), 3)
        f['evo'] = (f['evo'] + [_punto(estado, j, f)])[-MAX_EVO:] if len(f['evo']) > 1 or j not in res['llegan'] else f['evo']
    _avisar_listos(estado, chicos)


def _vender(estado: dict, j: Any, club: str, monto: int) -> bool:
    """El chico se va de verdad a ese club, con contrato de mayor."""
    from alpha_football import market, traspasos_pendientes as TP
    from alpha_football.finanzas import contrato_inicial
    destino, mi = TP._club(estado, club), estado['mi_equipo']
    if destino is None or destino is mi or len(destino.jugadores) >= market.PLANTILLA_MAXIMA:       # se llenó mientras decidías
        cabe = [e for e in estado['liga'].equipos if e is not mi and len(e.jugadores) < market.PLANTILLA_MAXIMA]
        if not cabe:
            return False
        destino = max(cabe, key=lambda e: int(e.balance))
        club = destino.nombre
    lista = [x for x in _chicos(estado) if x.id != j.id]
    al_salir(estado, j, 'vendido', club, monto)
    _guardar(estado, lista)
    _mover_caja(estado, monto, f"Venta de {j.nombre_completo} (cantera)", 'ventas')
    destino.balance = int(destino.balance) - monto
    j.joya, j.canterano = False, mi.nombre
    j.valor = market.calcular_valor(j)
    j.salario, j.contrato_anios, j.clausula = contrato_inicial(j)
    destino.jugadores.append(j)
    try:
        from alpha_football.negociacion import registrar_pase
        registrar_pase(estado, j, mi.nombre, destino.nombre, monto, True, cantera=True)
    except Exception as e:
        logger.error(f"cantera: no se pudo anotar el pase de {j.apellido}: {e}")
    return True


# ════════════════════════════════════════════════════════════ préstamo directo desde la cantera
def destinos_prestamo(estado: dict, j: Any) -> list:
    """Tres clubes que lo recibirían: [(equipo, nivel, 'Titular'|'Rota'|'Banca')], de más a menos minutos."""
    from alpha_football import prestamos as PR
    from alpha_football.market import PLANTILLA_MAXIMA, nivel_club
    mi, pool = estado['mi_equipo'], []
    for eq in PR._equipos(estado):
        if eq is mi or len(eq.jugadores) >= PLANTILLA_MAXIMA - 1 or PR._es_internacional(eq):
            continue
        pool.append((int(nivel_club(eq)), eq))
    elegidos = []
    for meta in (-1, 4, 9):                                 # uno a su medida, uno que le exige y uno que le queda grande
        libres = [x for x in pool if x[1] not in [e[0] for e in elegidos]]
        if libres:
            nivel, eq = min(libres, key=lambda x: (abs(x[0] - j.overall - meta), x[1].nombre))
            d = nivel - j.overall
            elegidos.append((eq, nivel, "Titular" if d <= 1 else "Rota" if d <= 6 else "Banca"))
    return sorted(elegidos, key=lambda x: x[1])


def prestar(estado: dict, ident: int, club: Any, meses: int = 12) -> tuple:
    """Firma con los grandes y se va cedido a jugar. (ok, mensaje)."""
    from alpha_football import cantera as K, prestamos as PR
    mi = estado['mi_equipo']
    ok, msg = K.subir(estado, ident)
    if not ok:
        return False, msg
    j = mi.jugadores[-1]
    texto = PR.iniciar(estado, j, mi, club, meses, 50)
    r = next((x for x in _casa(estado)['chicos'] if x['id'] == j.id), None)
    if r:
        r['cedido'] = club.nombre
    return True, texto


# ════════════════════════════════════════════════════════════ sucesos
def _rival_que_compra(estado: dict, az: random.Random, monto: int = 0) -> str:
    """Un club de tu liga. Con `monto`, uno que tenga cupo y plata para el doble (por si le regateas); '' si no hay."""
    from alpha_football.market import PLANTILLA_MAXIMA
    otros = [e.nombre for e in estado['liga'].equipos if e is not estado['mi_equipo']
             and (not monto or (len(e.jugadores) < PLANTILLA_MAXIMA and int(e.balance) >= monto * 2))]
    return az.choice(otros) if otros else ''


def _figura(estado: dict) -> Any:
    return max((j for j in estado['mi_equipo'].jugadores), key=lambda j: j.overall, default=None)


def _candidatos(estado: dict, clave: str, chicos: list) -> list:
    """A quién le puede pasar."""
    def f(j):
        return ficha(estado, j)

    def tiene(j, *r):
        return bool(set(f(j)['rasgos']) & set(r))
    reglas = {
        'oferta': lambda j: j.edad >= 16 and j.potencial >= _nivel(estado) - 6,
        'padres': lambda j: not con_contrato(estado, f(j)) and j.edad >= 15,
        'deja': lambda j: f(j)['animo'] < 62 or tiene(j, 'casero', 'nervioso', 'perezoso'),
        'estalla': lambda j: nota_reciente(f(j)) >= 7.0,
        'tarde': lambda j: tiene(j, 'tarde', 'perezoso', 'fiestero', 'celular'),
        'pelea': lambda j: len(chicos) > 1 and tiene(j, 'egoista', 'guapo', 'lider', 'celular', 'firulete', 'fiestero', 'cabalero'),
        'examen': lambda j: j.edad <= 17 and not tiene(j, 'estudioso'),
        'viral': lambda j: tiene(j, 'firulete', 'celular', 'zurda', 'egoista'),
        'estiron': lambda j: j.edad <= 17,
        'agente': lambda j: j.potencial >= _nivel(estado) - 4 and not con_contrato(estado, f(j)),
        'nostalgia': lambda j: tiene(j, 'casero', 'callado', 'nervioso') or f(j).get('lejos'),
        'buffet': lambda j: tiene(j, 'tragon', 'perezoso', 'fiestero'),
        'seleccion': lambda j: nota_reciente(f(j)) >= 6.6 and j.edad >= 16,
        'banca': lambda j: f(j)['min'] < 45 * max(1, vida(estado)['liga']['ronda']),
        'beca': lambda j: tiene(j, 'estudioso', 'callado') or j.edad >= 17,
        'cano': lambda j: tiene(j, 'firulete', 'zurda', 'sangre_fria', 'vision'),
    }
    return [j for j in chicos if reglas.get(clave, lambda _j: True)(j)]


def _nuevo_suceso(estado: dict, v: dict, chicos: list, az: random.Random) -> Optional[dict]:
    ocupados = {s['chico'] for s in v['sucesos']}
    libres = [j for j in chicos if j.id not in ocupados]
    claves = [k for k in B.SUCESOS if k not in v['usados']]
    az.shuffle(claves)
    for clave in claves:
        cands = _candidatos(estado, clave, libres)
        if not cands:
            continue
        pesos = [1 + (sum(B.RASGOS[r][5] for r in ficha(estado, j)['rasgos'] if r in B.RASGOS) if clave in ('tarde', 'pelea', 'deja', 'buffet')
                      else max(0, (j.potencial - 60) / 8)) for j in cands]
        j = az.choices(cands, weights=pesos)[0]
        otro = az.choice([x for x in chicos if x.id != j.id]) if clave == 'pelea' else None
        figura = _figura(estado) if clave in ('idolo', 'cano') else None
        monto = _oferta(estado, j) if clave == 'oferta' else 0
        rival = _rival_que_compra(estado, az, monto)
        if monto and not rival:
            continue                                        # nadie tiene cupo y plata para comprarlo
        s = {'id': v['n'] * 10 + len(v['sucesos']), 'clave': clave, 'chico': j.id, 'n': j.nombre_completo, 'c': j.apellido, 'edad': int(j.edad),
             'ronda': v['liga']['ronda'] - 1, 'rival': rival, 'd': otro.apellido if otro else '',
             'otro': otro.id if otro else 0, 'figura': figura.apellido if figura else '', 'monto': monto}
        v['sucesos'].append(s)
        v['usados'] = (v['usados'] + [clave])[-12:]
        d = textos(estado, s)
        _correo(estado, d['titulo'], f"{d['texto']} Puede decidir en la pantalla de la cantera; si no, lo arregla el coordinador a su manera.")
        return s
    return None


def _oferta(estado: dict, j: Any) -> int:
    """Una propina seria: parte del valor, con un tope atado a los ingresos del club."""
    from alpha_football.market import calcular_valor
    crudo = min(calcular_valor(j) * .30, _ingresos(estado) * .025)
    paso = 100_000 if crudo >= 1_000_000 else 10_000
    return max(20_000, int(round(crudo / paso)) * paso)


def _llenar(s: dict, t: str) -> str:
    from alpha_football.ciudad import dinero
    return t.format(n=s['n'], c=s['c'], d=s.get('d', ''), edad=s.get('edad', ''), rival=s.get('rival', ''), figura=s.get('figura', ''),
                    monto=dinero(s.get('monto', 0)))


def sucesos(estado: dict) -> list:
    """Los que esperan una decisión, del más viejo al más nuevo."""
    v = vida(estado)
    return [s for s in (v or {}).get('sucesos') or [] if s.get('clave') in B.SUCESOS and str(s.get('chico')) in v['chicos']]


def _cuesta(estado: dict, o: dict) -> int:
    return sum(precio(estado, e[1]) for e in o.get('ef', ()) if e[0] == 'plata' and e[1] < 0)


def _alcanza(estado: dict, cuesta: int) -> bool:
    return not cuesta or int(estado['mi_equipo'].balance) >= cuesta


def se_puede(estado: dict, s: dict, opcion: int) -> bool:
    """La opción existe y hay plata en caja para pagarla (siempre hay al menos una gratis)."""
    ops = B.SUCESOS[s['clave']]['opciones']
    return 0 <= opcion < len(ops) and _alcanza(estado, _cuesta(estado, ops[opcion]))


def textos(estado: dict, s: dict) -> dict:
    """{'titulo', 'texto', 'escena', 'opciones': [(texto, costo)]} listo para dibujar."""
    from alpha_football.ciudad import dinero
    d, ops = B.SUCESOS[s['clave']], []
    for o in d['opciones']:
        cuesta = _cuesta(estado, o)
        nota = f"Cuesta {dinero(cuesta)}" + ("" if _alcanza(estado, cuesta) else ": no alcanza la plata")
        ops.append((_llenar(s, o['t']), nota if cuesta else "Puede salir mal" if 'p' in o else ""))
    return {'titulo': _llenar(s, d['titulo']), 'texto': _llenar(s, d['texto']), 'escena': d['escena'], 'opciones': ops}


def _aplicar(estado: dict, s: dict, efectos: tuple, az: random.Random) -> list:
    """Aplica los efectos y devuelve lo que cambió, en palabras."""
    v, notas = vida(estado), []
    lista, j = _buscar(estado, s['chico'])
    if j is None:
        return notas
    f, monto = ficha(estado, j), int(s.get('monto', 0) or 0)

    def animo(fich, n):
        fich['animo'] = round(max(5, min(98, fich['animo'] + n)), 1)
    for ef in efectos:
        k, x = ef[0], ef[1] if len(ef) > 1 else 0
        if k == 'animo':
            animo(f, x)
            notas.append(f"Ánimo {x:+d}")
        elif k in ('crece', 'mentor'):
            x = x or .15
            empujar(j, f, x, az)
            _guardar(estado, lista)
            notas.append("Mejora un poco" if 0 < x < .5 else "Mejora" if x > 0 else "Pierde ritmo")
        elif k == 'saber':
            f['saber'] = round(min(1.0, f['saber'] + x), 3)
            notas.append("Lo conoces mejor")
        elif k == 'todos':
            for i, g in v['chicos'].items():
                if i != str(j.id):
                    animo(g, x)
            notas.append(f"Ánimo del grupo {x:+d}")
        elif k == 'otro' and str(s.get('otro')) in v['chicos']:
            animo(v['chicos'][str(s['otro'])], x)
            notas.append(f"Ánimo de {s['d']} {x:+d}")
        elif k == 'plata':
            from alpha_football.ciudad import dinero
            cuanto = precio(estado, x)
            cuanto = cuanto if x > 0 else -min(cuanto, max(0, int(estado['mi_equipo'].balance)))
            if cuanto:
                _mover_caja(estado, cuanto, f"Cantera: {s['n']}")
                notas.append(f"Caja {'+' if cuanto > 0 else '−'}{dinero(abs(cuanto))}")
        elif k == 'contrato':
            f['contrato'] = _temporada(estado) + CONTRATO_TEMPORADAS
            notas.append(f"Contrato hasta la temporada {f['contrato']}")
        elif k == 'doble':
            monto *= 2
        elif k == 'vender':
            from alpha_football.ciudad import dinero
            notas.append(f"Caja +{dinero(monto)}" if _vender(estado, j, s['rival'], monto) else "Nadie tenía cupo: se queda")
        elif k == 'se_va':
            al_salir(estado, j, 'se_fue')
            _guardar(estado, [x_ for x_ in lista if x_.id != j.id])
            notas.append("Deja la cantera")
        elif k == 'hermano':
            from alpha_football import cantera as K
            h = K.generar_canterano(estado, estado['mi_equipo'], az)
            h.apellido, h.edad, h.nacionalidad = j.apellido, 15, j.nacionalidad
            _guardar(estado, lista + [h])
            notas.append(f"Llega {h.nombre_completo}")
    return notas


def resolver(estado: dict, ident: int, opcion: int) -> dict:
    """Decide. Devuelve {'texto', 'notas'} (vacío si ya no estaba)."""
    v = vida(estado)
    s = next((x for x in sucesos(estado) if x['id'] == ident), None)
    if s is None or not se_puede(estado, s, opcion):
        return {}
    az = _azar(estado, v)
    o = B.SUCESOS[s['clave']]['opciones'][opcion]
    r, ef = (o['bien'] if az.random() < o['p'] else o['mal']) if 'p' in o else (o['r'], o['ef'])
    v['sucesos'] = [x for x in v['sucesos'] if x['id'] != ident]
    texto = _llenar(s, r)
    notas = _aplicar(estado, s, ef, az)
    _anotar(estado, texto)
    return {'texto': texto, 'notas': notas}


# ════════════════════════════════════════════════════════════ captación
def puede_buscar(estado: dict, zona: str = 'barrio') -> tuple:
    from alpha_football import temporada as T
    v = vida(estado)
    if v.get('captacion') and v['captacion'].get('temporada') == _temporada(estado):
        return False, "Una salida por temporada. Los ojeadores también tienen familia."
    if (T.fin(estado) - _hoy(estado)).days < DIAS_PRUEBA + 10:
        return False, "La temporada se acaba: no hay tiempo para una prueba."
    if int(estado['mi_equipo'].balance) < precio(estado, B.ZONAS[zona][2]):
        return False, "No hay plata en caja para ese viaje."
    return True, ""


def buscar(estado: dict, zona: str, linea: str = '') -> tuple:
    """Manda a los ojeadores a `zona` a buscar `linea` ('' = lo que haya). (ok, mensaje)."""
    if zona not in B.ZONAS:
        return False, "Esa zona no existe."
    ok, motivo = puede_buscar(estado, zona)
    if not ok:
        return False, motivo
    _mover_caja(estado, -precio(estado, B.ZONAS[zona][2]), f"Captación: {B.ZONAS[zona][0].lower()}")
    dia = _hoy(estado) + timedelta(days=DIAS_PRUEBA)
    vida(estado)['captacion'] = {'temporada': _temporada(estado), 'zona': zona, 'linea': linea if linea in LJ.CUPOS else '',
                                 'dia': dia.isoformat(), 'estado': 'buscando', 'chicos': [], 'elegidos': []}
    return True, "Los ojeadores salieron con libreta, termo y una sombrilla."


# zona: (media frente al club, de menos a más; techo por encima de la media, de menos a más)
_PERFIL = {'barrio': ((21, 34), (10, 24)), 'region': ((19, 29), (11, 19)), 'extranjero': ((16, 25), (11, 20))}


def _prospectos(estado: dict, cap: dict, az: random.Random) -> list:
    from alpha_football import cantera as K, ciudad
    from alpha_football.nombres import nombre_unico
    from alpha_football.retiros import NOMBRES_POR_PAIS, _atributos_para
    mi, nivel, (baja, techo) = estado['mi_equipo'], _nivel(estado), _PERFIL[cap['zona']]
    extra, out = ciudad.extra(estado, 'academia'), []
    ruido = 6.5 - ciudad.nivel(estado, 'ojeadores')                       # con mejor red, el ojeador se equivoca menos
    for i in range(PROSPECTOS):
        j = K.generar_canterano(estado, mi, az, posicion=cap['linea'] if cap['linea'] and i < 4 else None)
        ovr = max(40, min(K.TOPE_MEDIA, nivel - az.randint(*baja) + extra))
        j.ataque, j.defensa, j.fisico, j.tecnica, j.mental = _atributos_para(j.posicion, ovr, az)
        j.potencial, j.edad = min(99, int(j.overall) + az.randint(*techo) + extra), az.randint(15, 17)
        if cap['zona'] == 'extranjero':
            j.nacionalidad = az.choice([p for p in sorted(NOMBRES_POR_PAIS) if p != j.nacionalidad])
            j.nombre, j.apellido = nombre_unico(j.nacionalidad, az)
        K._asegurar_brecha(j)
        visto = (j.potencial - nivel + 14) / 5 + az.gauss(0, ruido) / 5     # 0 a 4: qué tan bien lo pinta
        tramo = max(0, min(4, round(visto)))
        a = int(j.overall) - az.randint(1, 5)
        out.append({'j': j.to_dict(), 'frase': az.choice(B.FRASES_PRUEBA[tramo]), 'hoy': [a, a + 6]})
    return out


def prospectos(estado: dict) -> list:
    """[(Jugador, frase del ojeador, [media desde, hasta])] del día de pruebas."""
    from alpha_football.models import Jugador
    cap = (vida(estado) or {}).get('captacion') or {}
    return [(Jugador.from_dict(c['j']), c['frase'], c['hoy']) for c in cap.get('chicos') or []]


def elegir(estado: dict, indices: list) -> tuple:
    """Se quedan los elegidos del día de pruebas. (ok, mensaje)."""
    cap = (vida(estado) or {}).get('captacion') or {}
    indices = sorted({int(i) for i in indices if 0 <= int(i) < len(cap.get('chicos') or [])})
    if cap.get('estado') != 'prueba' or not indices or len(indices) > ELIGES:
        return False, f"Elige uno o {ELIGES}."
    llegan = [prospectos(estado)[i][0] for i in indices]
    _guardar(estado, _chicos(estado) + llegan)
    for j in llegan:
        f = ficha(estado, j)
        f['saber'] = .15
        if cap['zona'] == 'barrio':
            f['origen'] = 'barrio'
        elif cap['zona'] == 'extranjero':
            f['animo'], f['lejos'] = 50, True
    cap['estado'], cap['elegidos'] = 'hecha', indices
    return True, " y ".join(j.apellido for j in llegan) + (" se quedan" if len(llegan) > 1 else " se queda") + " en la cantera."


# ════════════════════════════════════════════════════════════ de la casa
_MUNDO: dict = {}


def _mundo(estado: dict) -> dict:
    """{(id, apellido): (jugador, club)}; se rehace cuando cambia el día o tu plantilla."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    mi = estado['mi_equipo']
    clave = (id(estado), mi.nombre, _temporada(estado), _hoy(estado), hash(tuple(j.id for j in mi.jugadores)), len(_casa(estado)['chicos']))
    if _MUNDO.get('clave') != clave:
        d = {(j.id, j.apellido): (j, 'Libre') for j in estado.get('free_agents_list') or []}
        for liga, _t, _d in ligas_de_la_partida(estado):
            for eq in liga.equipos:
                for j in eq.jugadores:
                    d[(j.id, j.apellido)] = (j, eq.nombre)
        for j in mi.jugadores:
            d[(j.id, j.apellido)] = (j, mi.nombre)
        _MUNDO.update(clave=clave, d=d)
    return _MUNDO['d']


def _sin_registro(estado: dict) -> None:
    """Partidas viejas: los que subieron antes de que existiera este libro."""
    club, lista = estado['mi_equipo'].nombre, _casa(estado)['chicos']
    ya = {(r['id'], r['apellido']) for r in lista}
    for (i, ap), (j, _c) in _mundo(estado).items():
        if getattr(j, 'canterano', '') == club and (i, ap) not in ya and len(lista) < MAX_CASA:
            _registrar(estado, j, 'subio')['t'] = int(getattr(j, 'llegada', 0) or 0) or 1


def de_la_casa(estado: dict) -> list:
    """Los que salieron de tu cantera, con dónde están: el registro y 'j', 'donde', 'como_va', 'hoy', 'pj', 'g', 'debut'."""
    _sin_registro(estado)
    mi, mundo, t = estado['mi_equipo'].nombre, _mundo(estado), _temporada(estado)
    debuts = {(m.get('jugador') or {}).get('id'): m for m in ((_dc(estado).get('momentos') or {}).get('lista') or []) if m.get('tipo') == 'debut'}
    fichas = {f.get('n'): f for f in ((_dc(estado).get('album') or {}).get('jugadores') or {}).values() if isinstance(f, dict)}
    out = []
    for r in reversed(_casa(estado)['chicos']):
        j, club = mundo.get((r['id'], r['apellido']), (None, ''))
        x = dict(r, j=j, club=club or r.get('club', ''), hoy=int(j.overall) if j else 0, debut=debuts.get(r['id']), pj=0, g=0)
        if fichas.get(f"{r['nombre']} {r['apellido']}"):
            from alpha_football import album
            res = album.resumen(fichas[f"{r['nombre']} {r['apellido']}"])
            x['pj'], x['g'] = int(res['pj']), int(res['g'])
        prestamo = (getattr(j, 'prestamo', None) or {}) if j else {}
        if j is None and r['como'] in ('se_fue', 'liberado'):
            pareja = B.DESTINOS[r['id'] % len(B.DESTINOS)]
            x['donde'], x['como_va'] = "Fuera del fútbol grande", pareja[0 if t - r['t'] < 2 else 1]
        elif j is None:
            x['donde'], x['como_va'] = (f"Se fue a {r['club']}" if r.get('club') else "Colgó los guayos"), "Ya no aparece en las planillas."
        elif prestamo.get('dueno') == mi:
            x['donde'], x['como_va'] = f"Cedido en {club}", _como_va(r, j)
        elif club == mi:
            x['donde'], x['como_va'] = "En tu primer equipo", _como_va(r, j)
        elif club == 'Libre':
            x['donde'], x['como_va'] = "Sin equipo", "Tiene el teléfono cargado y con volumen."
        else:
            x['donde'], x['como_va'] = f"En {club}", _como_va(r, j)
        out.append(x)
    orden = {'subio': 0, 'vendido': 1}
    return sorted(out, key=lambda x: (orden.get(x['como'], 2), -x['hoy'], -x['t']))


def _como_va(r: dict, j: Any) -> str:
    d = int(j.overall) - int(r['media'])
    return (f"Creció {d} puntos desde que salió. Dice que siempre lo supo." if d >= 8 else f"Va {d} puntos arriba de como salió." if d > 1
            else "Sigue igual que el día que salió. Igual de peinado." if d >= -1 else f"Bajó {-d} puntos. Culpa al clima.")


def resumen_casa(estado: dict) -> dict:
    lista = _casa(estado)
    chicos = lista['chicos']
    return {'subieron': sum(1 for r in chicos if r['como'] == 'subio'), 'plata': sum(int(r.get('plata', 0) or 0) for r in chicos),
            'titulos': list(lista['titulos'])}
