# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — HISTORIAS DE LA CARRERA
Historias por capítulos que se cruzan con lo que pasa en la carrera: cada capítulo espera un hecho real (un gol,
una derrota, el clásico...) o su plazo, se decide, y la decisión cambia lo que viene. Los textos están en
data/historias/. Todo vive en datos_carrera['historias'] (solo tipos JSON). Sin pygame.

- cierre_jornada(estado): el único enganche por jornada (lo llama noticias.cierre_jornada).
- por_mostrar(estado) / pendiente(estado): el capítulo que espera decisión.
- decidir(estado, id, opcion): aplica la decisión y devuelve qué pasó.
- libro(estado): las historias para releer.
"""
from __future__ import annotations

import logging
import random
from typing import Optional

from alpha_football.data.historias import HISTORIAS

logger = logging.getLogger(__name__)

POR_ID = {h['id']: h for h in HISTORIAS}
MAX_ACTIVAS = 2
CADA = 5                    # jornadas entre el comienzo de una historia y la siguiente
PRIMERA = 1                 # la primera llega tras el primer partido de liga
ESPERA_MAX = 3              # jornadas sin decidir antes de que el capítulo se decida solo
LESION_LARGA = 90           # días: con una baja así, la historia se cierra
TOPE_PLATA = 0.04           # lo máximo que las historias pueden dejar en caja por temporada (fracción de ingresos)
COSAS_TOPO = ("un termo de aromática", "unos audífonos rojos", "un chicle de menta")

SALIDAS = {
    'se_fue': ("Se fue antes del final", "{baja} ya no está en {club}. La historia se quedó sin su último capítulo."),
    'lesion': ("La camilla dijo otra cosa", "{baja} tiene para meses. Lo que venía quedará para otro día."),
    'otro_dt': ("Cambio de banca", "A {baja} lo sacaron de {rival}. La historia se quedó sin rival."),
    'despido': ("Cambiaste de banco", "Te fuiste de {origen} con la caja en la mano y la historia se quedó allá."),
}


# ════════════════════════════════════════════════════════════ estado
def datos(estado: dict) -> dict:
    """datos_carrera['historias'], creado y completado si falta (partidas viejas)."""
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    d = dc.get('historias')
    if not isinstance(d, dict):
        d = dc['historias'] = {}
    for clave, valor in (('reloj', 0), ('proxima', PRIMERA), ('activas', []), ('terminadas', []), ('vistas', [])):
        if not isinstance(d.get(clave), type(valor)):
            d[clave] = valor
    return d


def _nom(j) -> str:
    return f"{getattr(j, 'nombre', '')} {getattr(j, 'apellido', '')}".strip()


def _plantel(estado: dict) -> list:
    return list(getattr(estado.get('mi_equipo'), 'jugadores', []) or [])


def jugador(estado: dict, inst: dict, rol: str):
    """El jugador real de ese rol, si sigue en tu plantilla."""
    ficha = inst.get('elenco', {}).get(rol) or {}
    if not ficha.get('real') and not ficha.get('fichado'):      # fichado: espera en la cantera hasta que lo subas
        return None
    return next((j for j in _plantel(estado)
                 if j.id == ficha.get('id') and _nom(j) == ficha.get('nombre')), None)


def _snapshot(j) -> dict:
    """La cara y la ropa de un jugador, para dibujarlo aunque después se vaya."""
    return {'real': True, 'id': j.id, 'nombre': _nom(j), 'dorsal': int(getattr(j, 'dorsal', 0) or 0),
            'pos': j.posicion, 'pais': getattr(j, 'nacionalidad', '') or '', 'edad': int(j.edad),
            'cara': getattr(j, 'cara', '') or ''}


# ════════════════════════════════════════════════════════════ reparto
def _once(estado: dict) -> set:
    al = estado.get('alineacion_activa') or getattr(estado.get('mi_equipo'), 'alineacion_activa', None)
    js = _plantel(estado)
    return {js[i].id for i in (getattr(al, 'titulares', []) or []) if 0 <= i < len(js)}


def _elegir(estado: dict, como: str, libres: list, rng: random.Random):
    """Un jugador de la plantilla según el papel; None si no hay quién."""
    if not libres:
        return None
    if como == 'veterano':
        c = [j for j in libres if j.edad >= 32]
        return max(c, key=lambda j: (j.overall, j.edad)) if c else None
    if como == 'suplente_por':
        once = _once(estado)
        c = [j for j in libres if j.posicion == 'POR' and j.id not in once]
        return max(c, key=lambda j: (j.edad, j.overall)) if c else None
    if como == 'figura':
        c = sorted((j for j in libres if j.posicion != 'POR'), key=lambda j: -j.overall)[:4]
        return rng.choice(c) if c else None
    once = _once(estado)
    c = [j for j in libres if j.id in once] or libres
    return rng.choice(c)


def _rival(estado: dict, rng: random.Random) -> Optional[dict]:
    """Un club de tu liga con su DT, para las historias con rival."""
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    otros = [e for e in getattr(liga, 'equipos', []) or [] if e.id != mi.id]
    if not otros:
        return None
    club = rng.choice(otros)
    dt = None
    try:
        from alpha_football import entrenadores as EN
        EN.asegurar_dts(estado)
        dt = EN.dt_de(estado, club)
    except Exception as e:
        logger.error(f"historias: no se pudo leer el DT de {club.nombre}: {e}")
    dt = dt or {}
    return {'club': club.nombre, 'dt': {'nombre': str(dt.get('nombre') or "el Profe Candado"), 'traje': True,
                                       'edad': int(dt.get('edad') or 50), 'pais': dt.get('nacionalidad') or ''}}


def _repartir(estado: dict, h: dict, rng: random.Random) -> Optional[dict]:
    """Instancia nueva de la historia con su elenco; None si no hay quién la protagonice."""
    mi = estado.get('mi_equipo')
    ocupados = {e.get('id') for a in datos(estado)['activas'] for e in a.get('elenco', {}).values() if e.get('real')}
    libres = [j for j in _plantel(estado) if j.id not in ocupados and j.disponible]
    inst = {'id': h['id'], 'cap': h['inicio'], 'club': mi.nombre, 'marcas': [], 'hechos': [], 'log': [],
            'elenco': {}, 'vars': {}, 'listo': False, 'avisado': False}
    for rol, como in h['elenco'].items():
        if isinstance(como, dict):
            from alpha_football.cantera import _siguiente_id      # reserva un id: la cara no cambia si luego lo fichas
            inst['elenco'][rol] = dict(como, real=False, id=_siguiente_id(estado))
        elif como == 'dt_rival':
            rival = _rival(estado, rng)
            if rival is None:
                return None
            inst['elenco'][rol] = dict(rival['dt'], real=False, id=rival['dt']['nombre'], club=rival['club'])
            inst['vars']['rival'] = rival['club']
        else:
            j = _elegir(estado, como, libres, rng)
            if j is None:
                return None
            libres = [x for x in libres if x is not j]
            inst['elenco'][rol] = _snapshot(j)
    if h.get('topo'):
        cosas = rng.sample(COSAS_TOPO, 3)
        topo = rng.choice('abc')
        inst['vars'].update(cosa_a=cosas[0], cosa_b=cosas[1], cosa_c=cosas[2], topo=topo,
                            cosa_topo=cosas['abc'.index(topo)])
    return inst


def empezar(estado: dict, hid: Optional[str] = None, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Arranca una historia nueva (`hid`: esa, para pruebas). No repite hasta haber visto casi todas."""
    rng = rng or random.Random()
    d = datos(estado)
    activas = {a['id'] for a in d['activas']}
    if hid:
        candidatas = [POR_ID[hid]] if hid in POR_ID and hid not in activas else []
    else:
        if len([h for h in HISTORIAS if h['id'] not in d['vistas']]) <= 1:
            d['vistas'] = [i for i in d['vistas'] if i in activas]
        candidatas = [h for h in HISTORIAS if h['id'] not in d['vistas'] and h['id'] not in activas]
        rng.shuffle(candidatas)
    for h in candidatas:
        inst = _repartir(estado, h, rng)
        if inst is None:
            continue
        inst['desde'] = d['reloj']
        _fotografiar(estado, inst)
        d['activas'].append(inst)
        if h['id'] not in d['vistas']:
            d['vistas'].append(h['id'])
        return inst
    return None


def _fotografiar(estado: dict, inst: dict) -> None:
    """Goles y partidos de los protagonistas al empezar a esperar el capítulo."""
    marcas = {}
    for rol in inst['elenco']:
        j = jugador(estado, inst, rol)
        if j is not None:
            marcas[rol] = [int(j.goles), int(j.partidos_jugados)]
    inst['foto'] = marcas


# ════════════════════════════════════════════════════════════ hechos de la carrera
def _ultimo_partido(estado: dict):
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    jugados = [p for p in getattr(liga, 'calendario', []) or []
               if p.jugado and mi.id in (p.local_id, p.visitante_id)]
    return max(jugados, key=lambda p: p.jornada) if jugados else None


def hechos(estado: dict) -> set:
    """Lo que acaba de pasar en la carrera (sin mirar a los protagonistas)."""
    out: set = set()
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    try:
        p = _ultimo_partido(estado)
        if p is not None:
            local = p.local_id == mi.id
            gf, gc = (p.goles_local, p.goles_visitante) if local else (p.goles_visitante, p.goles_local)
            out.add('victoria' if gf > gc else 'derrota' if gf < gc else 'empate')
            if gc == 0:
                out.add('valla')
            rival = next((e for e in liga.equipos if e.id == (p.visitante_id if local else p.local_id)), None)
            if rival is not None:
                out.add('rival:' + rival.nombre)
                from alpha_football.data.clasicos import es_clasico
                if es_clasico(mi, rival):
                    out.add('clasico')
    except Exception as e:
        logger.error(f"historias: no se pudo leer el último partido: {e}")
    ult = list((estado.get('datos_carrera') or {}).get('ult_res', []) or [])
    if len(ult) >= 2 and 'G' not in ult[-2:]:
        out.add('sin_ganar')
    if ult[-2:] == ['G', 'G']:
        out.add('racha')
    try:
        jornada, total = int(liga.jornada_actual), int(liga.num_jornadas)
        if jornada >= total - 5:
            out.add('recta_final')
        tabla = sorted(liga.equipos, key=lambda e: (-e.puntos, -(e.gf - e.gc), -e.gf))
        puesto = next(i for i, e in enumerate(tabla) if e.id == mi.id) + 1
        if jornada > 4:
            out.add('arriba' if puesto <= 3 else 'abajo' if puesto > len(tabla) // 2 else 'media_tabla')
        from alpha_football import market
        if market.ventana_mercado_abierta(jornada, total, estado=estado):
            out.add('mercado')
    except Exception as e:
        logger.error(f"historias: no se pudo leer la tabla: {e}")
    return out


def _hechos_de(estado: dict, inst: dict, comunes: set) -> set:
    out = set(comunes)
    if 'rival:' + str(inst.get('vars', {}).get('rival', '')) in comunes:
        out.add('rival')
    j = jugador(estado, inst, 'j')
    if j is not None:
        goles, partidos = inst.get('foto', {}).get('j', (j.goles, j.partidos_jugados))
        if j.partidos_jugados < partidos or j.goles < goles:      # empezó otra temporada: las cuentas volvieron a cero
            goles = partidos = 0
        if j.goles > goles:
            out.add('gol')
        if j.partidos_jugados > partidos:
            out.add('juega')
        if int(getattr(j, 'jornadas_sin_jugar', 0) or 0) >= 1:
            out.add('banco')
        if j.lesion_dias > 0:
            out.add('lesion')
    return out


# ════════════════════════════════════════════════════════════ salidas
def _cambio_de_dt(estado: dict, ficha: dict) -> bool:
    """¿El técnico rival de la historia ya no dirige ese club?"""
    from alpha_football import entrenadores as EN
    club = next((e for e in getattr(estado.get('liga'), 'equipos', []) or [] if e.nombre == ficha['club']), None)
    dt = EN.dt_de(estado, club) if club is not None else None
    return bool(dt and dt.get('nombre')) and ficha.get('nombre') not in (dt['nombre'], "el Profe Candado")


def _salida_de(estado: dict, inst: dict) -> Optional[str]:
    h = POR_ID.get(inst.get('id'))
    if h is None or inst.get('cap') not in h['capitulos']:
        return 'borrar'
    mi = estado.get('mi_equipo')
    if mi is None:
        return None
    if inst.get('club') != mi.nombre:
        return 'despido'
    for rol, ficha in inst.get('elenco', {}).items():
        inst.setdefault('vars', {})['baja'] = ficha.get('nombre', '')
        if ficha.get('club') and _cambio_de_dt(estado, ficha):
            return 'otro_dt'
        if not ficha.get('real'):
            continue
        j = jugador(estado, inst, rol)
        if j is None:
            return 'se_fue'
        if j.lesion_dias > LESION_LARGA and not h.get('aguanta_lesion'):
            return 'lesion'
    return None


def revisar(estado: dict) -> None:
    """Cierra las historias que se quedaron sin protagonista (venta, lesión larga o cambio de club)."""
    if estado.get('mi_equipo') is None:
        return
    d = datos(estado)
    for inst in list(d['activas']):
        motivo = _salida_de(estado, inst)
        if motivo == 'borrar':
            d['activas'].remove(inst)
        elif motivo:
            _terminar(estado, inst, motivo)


def _terminar(estado: dict, inst: dict, clave: str) -> dict:
    """Saca la historia de las activas, la pasa al libro y publica su noticia."""
    d = datos(estado)
    h = POR_ID[inst['id']]
    if clave in SALIDAS and clave not in h['finales']:
        titulo, texto = (h.get('salidas') or {}).get(clave) or SALIDAS[clave]
        final = {'titulo': titulo, 'texto': texto, 'titular': f"{h['titulo']}: {titulo.lower()}",
                 'noticia': texto, 'tono': 'agridulce'}
    else:
        final = h['finales'][clave]
    textos = {k: formatear(estado, inst, final[k]) for k in ('titulo', 'texto', 'titular', 'noticia')}
    registro = {'id': inst['id'], 'final': clave, 'textos': textos, 'tono': final['tono'], 'log': inst['log'],
                'elenco': inst['elenco'], 'club': inst.get('club', ''),
                'temporada': int(estado.get('temporada', 1) or 1)}
    d['terminadas'].append(registro)
    del d['terminadas'][:-60]
    if inst in d['activas']:
        d['activas'].remove(inst)
    try:
        from alpha_football import noticias
        prota = jugador(estado, inst, 'j')
        noticias.publicar(estado, 'vestuario', textos['titular'], textos['noticia'],
                          jugadores=[prota] if prota is not None else (),
                          equipos=[estado['mi_equipo']], historia=inst['id'])
    except Exception as e:
        logger.error(f"historias: no se pudo publicar el final de {inst['id']}: {e}", exc_info=True)
    return registro


# ════════════════════════════════════════════════════════════ textos
class _Vars(dict):
    def __missing__(self, clave):
        return '{' + clave + '}'


def variables(estado: dict, inst: dict) -> dict:
    out = _Vars(inst.get('vars', {}))
    out['club'] = getattr(estado.get('mi_equipo'), 'nombre', '') or 'el club'
    out['origen'] = inst.get('club') or out['club']
    out['dt'] = (str(estado.get('dt_nombre', '') or '').split() or ["Míster"])[-1]
    for rol, ficha in inst.get('elenco', {}).items():
        nombre = str(ficha.get('nombre') or '')
        out[rol] = nombre
        out[rol + 'n'] = nombre.split()[-1] if nombre else ''
    return out


def formatear(estado: dict, inst: dict, texto: str) -> str:
    try:
        return str(texto).format_map(variables(estado, inst))
    except (ValueError, IndexError) as e:
        logger.error(f"historias: texto mal escrito en {inst.get('id')}: {e}")
        return str(texto)


def _cumple(inst: dict, cond: str) -> bool:
    if not cond:
        return True
    if cond.startswith('no:'):
        return not _cumple(inst, cond[3:])
    return cond in inst.get('marcas', []) or cond in inst.get('hechos', [])


def capitulo(estado: dict, inst: dict) -> dict:
    """El capítulo pendiente con los textos ya armados: {'numero', 'titulo', 'historia', 'vinetas', 'opciones'}."""
    h = POR_ID[inst['id']]
    cap = h['capitulos'][inst['cap']]
    vinetas = []
    for v in cap['vinetas']:
        cartel = v['cartel']
        if isinstance(cartel, tuple):
            cartel = cartel[0] if inst.get('hecho') else cartel[1]
        lineas = [(ln[0], formatear(estado, inst, ln[1])) for ln in v['lineas']
                  if len(ln) < 3 or _cumple(inst, ln[2])]
        vinetas.append({'escena': v['escena'], 'quienes': v['quienes'], 'cartel': formatear(estado, inst, cartel),
                        'lineas': lineas})
    opciones = [{'texto': formatear(estado, inst, o['texto']), 'detalle': formatear(estado, inst, o['detalle']),
                 'efectos': o['efectos'], 'indice': i}
                for i, o in enumerate(cap['opciones']) if _cumple(inst, o['si'])]
    return {'numero': len(inst['log']) + 1, 'titulo': cap['titulo'], 'historia': h['titulo'],
            'vinetas': vinetas, 'opciones': opciones}


# ════════════════════════════════════════════════════════════ efectos
def _ingresos(estado: dict) -> int:
    from alpha_football.finanzas import base_ingresos
    liga = estado.get('liga')
    return base_ingresos(estado.get('mi_equipo'), getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1)


def _plata(estado: dict, fraccion: float) -> Optional[str]:
    mi, d = estado.get('mi_equipo'), datos(estado)
    base = _ingresos(estado)
    monto = int(round(base * float(fraccion), -3))
    t = int(estado.get('temporada', 1) or 1)
    if d.get('plata_temporada') != t:
        d['plata_temporada'], d['plata'] = t, 0
    if monto > 0:
        monto = max(0, min(monto, int(base * TOPE_PLATA) - int(d.get('plata', 0))))
    else:
        monto = -min(-monto, max(0, int(mi.balance)))
    if not monto:
        return None
    mi.balance = int(mi.balance) + monto
    d['plata'] = int(d.get('plata', 0)) + max(0, monto)
    from alpha_football.finanzas import anotar_movimiento
    anotar_movimiento(estado, "Historia de la carrera", monto, 'evento')
    cifra = f"${abs(monto) / 1_000_000:.1f}M" if abs(monto) >= 100_000 else f"${abs(monto):,}".replace(',', '.')
    return f"Caja {'+' if monto > 0 else '−'}{cifra}"


def _fichar(estado: dict, inst: dict, rol: str) -> Optional[str]:
    """El personaje inventado pasa a ser un juvenil de verdad de tu plantilla (o de la cantera si no hay cupo)."""
    ficha = inst['elenco'].get(rol)
    if not ficha or ficha.get('real') or ficha.get('fichado'):
        return None
    from alpha_football import cantera as K, market
    from alpha_football.finanzas import contrato_inicial
    mi = estado['mi_equipo']
    j = K.generar_canterano(estado, mi, random.Random(), posicion=ficha.get('pos') or 'DEL')
    partes = ficha['nombre'].split(' ', 1)
    j.id, j.nombre, j.apellido = ficha['id'], partes[0], partes[1] if len(partes) > 1 else ''
    j.edad, j.joya = int(ficha.get('edad') or 17), False
    j.canterano = mi.nombre
    j.valor = market.calcular_valor(j)
    j.salario, j.contrato_anios, j.clausula = contrato_inicial(j)
    j.contrato_anios = max(3, j.contrato_anios)
    j.llegada = int(estado.get('temporada', 1) or 1)
    if len(mi.jugadores) >= market.PLANTILLA_MAXIMA:
        K._guardar(estado, K.cantera(estado) + [j])
        ficha['fichado'] = True
        return f"{ficha['nombre']}: a la cantera (plantilla llena)"
    mi.jugadores.append(j)       # al final: los índices de la alineación no cambian
    inst['elenco'][rol] = _snapshot(j)
    return f"{ficha['nombre']} firma con el primer equipo"


def _corta(linea: str) -> str:
    """«A, B, C: …» con tres o más nombres se vuelve «3 jugadores: …»: la lista entera no cabe."""
    nombres, sep, resto = linea.partition(': ')
    n = len(nombres.split(', '))
    return f"{n} jugadores: {resto}" if sep and n > 2 else linea


def aplicar(estado: dict, inst: dict, efectos: list, rng: random.Random) -> list:
    """Aplica los efectos y devuelve una línea por cada uno. Un efecto que falla no tumba a los demás."""
    from alpha_football import eventos as EV
    lineas = []
    for ef in efectos:
        try:
            clave = ef[0]
            if clave == 'plata':
                linea = _plata(estado, ef[1])
            elif clave == 'confianza':
                linea = (EV.aplicar(estado, [('confianza', None, ef[1])], [], rng) or [None])[0]
            elif clave == 'prensa':
                from alpha_football import directiva as D
                D.ajustar_calif(estado, int(ef[1]))
                linea = f"Tu nombre en la prensa {int(ef[1]):+d}"
            elif clave == 'hinchada':
                from alpha_football.finanzas import _cambiar_popularidad
                _cambiar_popularidad(estado, ef[1])
                from alpha_football import crecimiento
                crecimiento.mover(estado, 'hinchada', float(ef[1]) * 0.3, "Lo que se vivió en las historias")
                linea = f"La hinchada {int(ef[1]):+d}"
            elif clave == 'fichar':
                linea = _fichar(estado, inst, ef[1])
            elif clave == 'cantera':
                from alpha_football import cantera as K
                j = K.generar_canterano(estado, estado['mi_equipo'], rng)
                K._guardar(estado, K.cantera(estado) + [j])
                linea = f"{_nom(j)} entra a la cantera"
            else:
                quien, valor = ef[1], ef[2]
                if quien in ('j', 'j2', 'j3'):
                    j = jugador(estado, inst, quien)
                    if j is None:
                        continue
                    linea = (EV.aplicar(estado, [(clave, 'j', valor)], [j], rng) or [None])[0]
                else:
                    protas = [j for j in (jugador(estado, inst, r) for r in ('j', 'j2', 'j3')) if j is not None]
                    linea = (EV.aplicar(estado, [(clave, quien, valor)], protas, rng) or [None])[0]
            if linea:
                lineas.append(_corta(linea))
        except Exception as e:
            logger.error(f"historias: no se pudo aplicar {ef!r} de {inst.get('id')}: {e}", exc_info=True)
    return lineas


# ════════════════════════════════════════════════════════════ decidir
def activa(estado: dict, hid: str) -> Optional[dict]:
    return next((a for a in datos(estado)['activas'] if a['id'] == hid), None)


def pendiente(estado: dict) -> Optional[dict]:
    """La historia con un capítulo esperando tu decisión (la que más lleva esperando)."""
    listas = [a for a in datos(estado)['activas'] if a.get('listo')]
    return min(listas, key=lambda a: a.get('desde_listo', 0)) if listas else None


def por_mostrar(estado: dict) -> bool:
    """¿Hay un capítulo nuevo que debe entrar solo? (una vez por capítulo)."""
    d = (estado.get('datos_carrera') or {}).get('historias')
    if not isinstance(d, dict) or not any(a.get('listo') for a in d.get('activas', [])):
        return False
    revisar(estado)
    return any(a.get('listo') and not a.get('avisado') for a in datos(estado)['activas'])


def decidir(estado: dict, hid: str, indice: int, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Aplica la decisión. Devuelve {'eleccion', 'texto', 'escena', 'quienes', 'efectos', 'final'} o None."""
    rng = rng or random.Random()
    inst = activa(estado, hid)
    if inst is None or not inst.get('listo'):
        return None
    h = POR_ID[hid]
    cap = h['capitulos'][inst['cap']]
    if not 0 <= indice < len(cap['opciones']) or not _cumple(inst, cap['opciones'][indice]['si']):
        return None
    contado = capitulo(estado, inst)
    op = dict(cap['opciones'][indice])
    for cond, cambios in op['ramas']:
        if cond.startswith('azar:'):
            vale = rng.random() < float(cond[5:])
        elif cond.startswith('acierta:'):
            vale = inst['vars'].get('topo') == cond[8:]
        else:
            vale = _cumple(inst, cond)
        if vale:
            extra = list(cambios.get('mas', []))
            op.update({k: v for k, v in cambios.items() if k != 'mas'})
            op['efectos'] = list(op['efectos']) + extra
            break
    eleccion = formatear(estado, inst, op['texto'])
    escena, quienes, texto = op['resultado']
    texto = formatear(estado, inst, texto)
    if op['marca']:
        inst['marcas'].extend(m for m in op['marca'].split() if m not in inst['marcas'])
    efectos = aplicar(estado, inst, op['efectos'], rng)
    inst['log'].append({'cap': inst['cap'], 'titulo': cap['titulo'], 'eleccion': eleccion, 'resultado': texto,
                        'escena': escena, 'quienes': quienes, 'efectos': efectos,
                        'lineas': [[inst['elenco'].get(r, {}).get('nombre') or
                                    {'yo': "Tú", 'presi': "El presidente"}.get(r, ''), t]
                                   for v in contado['vinetas'] for r, t in v['lineas']]})
    salida = {'eleccion': eleccion, 'texto': texto, 'escena': escena, 'quienes': quienes, 'efectos': efectos,
              'final': None, 'elenco': inst['elenco'], 'club': inst.get('club', '')}
    inst['listo'], inst['avisado'], inst['hecho'] = False, False, False
    if op['final']:
        salida['final'] = _terminar(estado, inst, op['final'])
    else:
        inst['cap'] = op['sigue']
        inst['desde'] = datos(estado)['reloj']
        _fotografiar(estado, inst)
    return salida


# ════════════════════════════════════════════════════════════ cierre de jornada
def _avisar(estado: dict, inst: dict) -> None:
    from alpha_football import correo as C
    cap = POR_ID[inst['id']]['capitulos'][inst['cap']]
    C.enviar(estado, 'club', f"Historia: {cap['titulo']}",
             f"Míster, hay novedades en «{POR_ID[inst['id']]['titulo']}». Capítulo {len(inst['log']) + 1}: "
             f"{cap['titulo']}. Le toca decidir a usted.", C.accion('historia_screen', "VER LA HISTORIA"))


def cierre_jornada(estado: dict, rng: Optional[random.Random] = None) -> None:
    """Una vez por partido de liga: salidas, capítulos que llegan y, si toca, una historia nueva."""
    if estado.get('liga') is None or estado.get('mi_equipo') is None:
        return
    rng = rng or random.Random()
    d = datos(estado)
    d['reloj'] += 1
    revisar(estado)
    comunes = hechos(estado)
    for inst in list(d['activas']):
        try:
            cap = POR_ID[inst['id']]['capitulos'][inst['cap']]
            if inst.get('listo'):
                if d['reloj'] - inst.get('desde_listo', d['reloj']) >= ESPERA_MAX:
                    validas = [i for i, o in enumerate(cap['opciones']) if _cumple(inst, o['si'])]
                    decidir(estado, inst['id'], cap['defecto'] if cap['defecto'] in validas else validas[0], rng)
                continue
            _preparar(estado, inst, cap, comunes, d['reloj'])
        except Exception as e:
            logger.error(f"historias: falló el capítulo de {inst.get('id')}: {e}", exc_info=True)
    if len(d['activas']) < MAX_ACTIVAS and d['reloj'] >= d['proxima']:
        try:
            nueva = empezar(estado, rng=rng)
            if nueva is not None:
                d['proxima'] = d['reloj'] + CADA
                _preparar(estado, nueva, POR_ID[nueva['id']]['capitulos'][nueva['cap']], comunes, d['reloj'])
        except Exception as e:
            logger.error(f"historias: no se pudo empezar una historia: {e}", exc_info=True)


def _preparar(estado: dict, inst: dict, cap: dict, comunes: set, reloj: int) -> None:
    """Marca el capítulo como listo si pasó su hecho (o venció su plazo) y manda el correo."""
    espera = reloj - inst.get('desde', reloj)
    primero = not inst['log']
    if espera < 1 and not primero:
        return
    ahora = _hechos_de(estado, inst, comunes)
    pasado = any(t == 'ya' or t == 'jornada' or t in ahora for t in cap['cuando'])
    if not (pasado or espera >= cap['plazo']):
        return
    inst.update(listo=True, avisado=False, hecho=pasado, desde_listo=reloj,
                hechos=sorted(h for h in ahora if not h.startswith('rival:')))
    _avisar(estado, inst)


# ════════════════════════════════════════════════════════════ el libro
def libro(estado: dict) -> list:
    """[{'historia', 'estado': 'terminada'|'curso'|'oculta', 'registro'}] en el orden del catálogo."""
    d = datos(estado)
    out = []
    for h in HISTORIAS:
        curso = activa(estado, h['id'])
        fin = next((t for t in reversed(d['terminadas']) if t['id'] == h['id']), None)
        if curso is not None and curso['log']:
            out.append({'historia': h, 'estado': 'curso', 'registro': curso})
        elif fin is not None:
            out.append({'historia': h, 'estado': 'terminada', 'registro': fin})
        elif curso is not None:
            out.append({'historia': h, 'estado': 'curso', 'registro': curso})
        else:
            out.append({'historia': h, 'estado': 'oculta', 'registro': None})
    return out
