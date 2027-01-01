# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Consecuencias de la rueda de prensa: varias preguntas, los diarios, promesas, reacciones por
personalidad, coherencia, topes y cierre con una sola noticia. Lógica pura (sin pygame); `prensa.py` la llama.
Todo lo que se guarda va en datos_carrera['prensa'] como JSON simple.
"""
from __future__ import annotations

import copy
import logging
import random
import re
from typing import Optional

from alpha_football import prensa_mercado, prensa_rendimiento, titulares as T
from alpha_football.prensa_banco_medios import BANCO_MEDIOS
from alpha_football.prensa_medios import MEDIOS, POR_RUEDA
try:
    from alpha_football.prensa_banco_diarios import BANCO_DIARIOS, TITULARES
except ImportError:
    BANCO_DIARIOS, TITULARES = {}, {}

logger = logging.getLogger(__name__)

GRANDES = ('copa_final', 'copa_semi', 'clasico', 'titulo', 'descenso', 'titulo_cerca', 'ultima_jornada', 'campeon_ya',
           'descendido', 'copa_penales')
TRATO_INICIAL, TRATO_MALO, TRATO_BUENO = 50, 30, 70
_TOPE_MORAL, _TOPE_POP, _TOPE_TRATO = 5, 2.0, 8
_TOPE_CONF = (-3, 2)
_CASTIGO_SALTAR = -4
_RUEDAS_RECORDADAS = 6
_MAX_PREGUNTA = 150
_PRUDENTES, _BRAVOS = ('humilde', 'diplomatico'), ('provocador', 'agresivo')
# al resolver la promesa: (moral, popularidad, confianza)
_PROMESA = {('motivador', 'gana'): (2, .6, 0), ('provocador', 'gana'): (3, 1.0, 0),
            ('motivador', 'pierde'): (-1, -.4, 0), ('provocador', 'pierde'): (-3, -1.2, -2)}
# lo que suena a «vamos a ganar»: solo esas frases se cobran después
_COMPROMISO = re.compile(r"^ganar|a ganar\b|para ganar|vamos a por|vamos con todo|ir con todo|por la copa|el título|la final es|vuelta a esto|dar la vuelta|una alegría|la sorpresa|cerrar el trabajo"
                         r"|nos pare|ser mejores|imponer|en ridículo|callarse|acabar el cuento|sufrir como|quien nos|son para nosotros", re.I)
# titulares de un medio que te trata mal o bien ({q} = quien habló)
_TORCIDOS = {
    'motivador': ("{q} vende ilusión y habrá que verlo", "{q} promete la luna", "Mucho discurso y poco plan de {q}", "{q} arenga, pero no convence"),
    'provocador': ("{q} habla de más antes de demostrar", "{q} busca pelea donde no la hay", "A {q} le sobra boca", "{q} se calienta solo"),
    'humilde': ("{q} se achica ante el micrófono", "{q} pide perdón antes de jugar", "{q} suena a derrota", "{q} baja los brazos y la voz"),
    'agresivo': ("{q} pierde las formas", "{q} golpea la mesa y no explica", "{q} levanta la voz y baja el nivel", "{q} se pelea hasta con el micrófono"),
    'ironico': ("{q} se burla y no responde", "El chiste de {q} no hizo reír", "{q} se esconde detrás de la broma", "{q} ríe solo"),
    'diplomatico': ("{q} se esconde en frases hechas", "{q} habla mucho y no dice nada", "{q} recita el manual", "{q} aburre hasta a su escudo"),
    'elogioso': ("{q} reparte flores y no explica nada", "{q} aplaude para no contestar", "{q} se pasa de dulce", "{q} vive en un jardín"),
    'evasivo': ("{q} no da la cara", "{q} huye de las preguntas", "{q} se queda mudo cuando toca hablar", "{q} mira para otro lado")}
_FAVORABLES = {
    'motivador': ("{q} contagia confianza", "{q} pone a todos a creer", "{q} enciende el ánimo", "Con {q} dan ganas de jugar"),
    'provocador': ("{q} no se guarda nada", "{q} habla claro y sin miedo", "{q} le pone sal a la semana", "{q} mete el dedo donde duele"),
    'humilde': ("{q} da una lección de humildad", "{q} habla con los pies en la tierra", "{q} da ejemplo", "La sencillez de {q} enamora"),
    'agresivo': ("{q} saca carácter", "{q} muestra los dientes", "{q} no se deja de nadie", "{q} defiende lo suyo a muerte"),
    'ironico': ("{q} brilla con su ingenio", "{q} se gana a la sala entre risas", "{q}, rápido de mente", "{q} responde con gracia"),
    'diplomatico': ("{q} pone calma y clase", "{q} responde como un señor", "{q} apaga el ruido con elegancia", "{q} da una lección de temple"),
    'elogioso': ("{q} respalda a los suyos", "{q} abraza a su plantel", "{q} saca pecho por su gente", "{q} reparte el mérito"),
    'evasivo': ("{q} prefiere hablar en la cancha", "{q} se guarda su plan", "{q} no regala pistas", "{q} deja la intriga servida")}


def _P():
    from alpha_football import prensa      # aquí adentro: prensa importa este módulo
    return prensa


def _acotar(v, lo, hi):
    return max(lo, min(hi, v))


def _datos(estado: dict) -> dict:
    pr = _P()._prensa(estado)
    if not isinstance(pr.get('medios'), dict):
        pr['medios'] = {}
    for clave in MEDIOS:
        if not isinstance(pr['medios'].get(clave), dict):
            pr['medios'][clave] = {'trato': TRATO_INICIAL}
        try:
            pr['medios'][clave]['trato'] = _acotar(int(pr['medios'][clave].get('trato', TRATO_INICIAL)), 0, 100)
        except (TypeError, ValueError, OverflowError):
            pr['medios'][clave]['trato'] = TRATO_INICIAL
    if not isinstance(pr.get('tonos'), list):
        pr['tonos'] = []
    return pr


def trato(estado: dict) -> dict:
    """{clave del medio: trato 0-100}."""
    try:
        medios = _datos(estado)['medios']
        return {k: int(medios[k].get('trato', TRATO_INICIAL)) for k in MEDIOS}
    except Exception as e:
        logger.error(f"prensa: no se pudo leer el trato con los medios: {e}")
        return {k: TRATO_INICIAL for k in MEDIOS}


def _nombre_corto(j) -> str:
    return str(getattr(j, 'apellido', '') or getattr(j, 'nombre', '?'))


def promete(fase: str, tono: str, texto: str) -> bool:
    """¿Esta respuesta deja una promesa? Solo en la previa, motivando o provocando, y si la frase habla de ganar."""
    return fase == 'pre' and tono in ('motivador', 'provocador') and bool(_COMPROMISO.search(texto or ''))


# ------------------------------------------------------------------ armar las preguntas
def _llenar(q: dict, marcas: dict) -> dict:
    def poner(t: str) -> str:
        for k, v in marcas.items():
            t = t.replace('{' + k + '}', str(v))
        return t
    usa = any('{jugador}' in t for t in [q['texto'], *q['respuestas'].values()])
    return {'texto': poner(q['texto']), 'respuestas': {t: poner(x) for t, x in q['respuestas'].items()}, 'usa_jugador': usa}


def _recortar_frase(frase: str, maximo: int) -> str:
    frase = frase.rstrip('.')
    if len(frase) <= maximo:
        return frase
    return frase[:maximo - 1].rsplit(' ', 1)[0].rstrip(',;:.') + '…'


def _de_promesa(rng, resuelta: dict, marcas: dict) -> dict:
    q = rng.choice(BANCO_MEDIOS[resuelta['resultado']])
    dijo = f"{resuelta['autor']} dijo" if resuelta.get('autor') else "dijo"
    libre = _MAX_PREGUNTA - len(q['texto'].replace('{frase}', '').replace('{dijo}', dijo))
    return _llenar(q, dict(marcas, dijo=dijo, frase=_recortar_frase(resuelta['frase'], libre)))


def _contextuales(estado: dict, ctx: dict, fase: str, resultado: Optional[str], motivo: str) -> list:
    """[(grupo de preguntas)] de lo demás que también se cumple en este momento, por prioridad."""
    P = _P()
    n, puesto, rival, jornada = ctx.get('n', 0), ctx.get('puesto', 0), ctx.get('rival_puesto', 0), ctx.get('jornada', 0)
    mala = ctx.get('derrotas', 0) >= P.RACHA_MALA or ctx.get('sin_ganar', 0) >= P.SIN_GANAR
    buena = ctx.get('racha', 0) >= P.RACHA_BUENA
    cumplen = [
        ('racha_mala', mala), ('racha_buena', buena), ('debut', jornada == 1), ('cierre', 0 < ctx.get('quedan', 99) <= 2),
        ('lesionados', fase == 'pre' and ctx.get('lesionados', 0) >= P.MIN_LESIONADOS),
        ('favorito', jornada >= 4 and puesto and rival and puesto <= 4 and rival >= n - 3),
        ('david', jornada >= 4 and puesto and rival and puesto > n // 2 and rival <= 3),
        ('rival_directo', jornada >= 4 and puesto and rival and abs(puesto - rival) == 1 and (puesto <= 4 or puesto >= n - 4)),
        ('figura', jornada >= 5 and ctx.get('goles_figura', 0) >= P.MIN_GOLES_FIGURA
         and (fase == 'pre' or P._figura_encaja(estado, ctx, resultado))),
    ]
    grupos = []
    for nombre, si in cumplen:
        if not si:
            continue
        if nombre in ('racha_mala', 'racha_buena'):
            grupos.append(BANCO_MEDIOS[nombre])
        if nombre != motivo:
            grupos.append((P.BANCO.get(nombre) or {}).get('pre') if fase == 'pre' else P._grupo_post(nombre, resultado))
    return [g for g in grupos if g]


def _de_la_pelota(estado: dict, resultado: Optional[str]) -> tuple:
    """(grupo de preguntas, tu % de posesión) si la pelota explica o contradice el resultado; si no, (None, 0)."""
    datos, mi = estado.get('postpartido') or {}, estado.get('mi_equipo')
    pelota, equipos = datos.get('posesion'), datos.get('equipos')
    if not pelota or not equipos or mi is None or mi.id not in (equipos[0].id, equipos[1].id):
        return None, 0
    pct = pelota[0 if equipos[0].id == mi.id else 1]
    if resultado == 'gana' and pct <= 38:
        return 'gana_sin_pelota', pct
    if pct >= 62 and resultado in ('gana', 'pierde'):
        return resultado + '_con_pelota', pct
    return None, 0


def _racha_con_este_partido(ctx: dict, resultado: str) -> dict:
    """Al armar el postpartido los contadores de logros todavía no incluyen el partido recién jugado."""
    return dict(ctx, racha=ctx.get('racha', 0) + 1 if resultado == 'gana' else 0,
                derrotas=ctx.get('derrotas', 0) + 1 if resultado == 'pierde' else 0,
                sin_ganar=0 if resultado == 'gana' else ctx.get('sin_ganar', 0) + 1)


def _asientos_validos(g) -> bool:
    if not isinstance(g, dict) or not isinstance(g.get('medios'), list) or not isinstance(g.get('gente'), dict):
        return False
    medios = [m for m in g['medios'] if isinstance(m, str) and m in MEDIOS]
    return len(set(medios)) == len(g['medios']) == POR_RUEDA and all(
        type(g['gente'].get(m)) is int and 0 <= g['gente'][m] < len(MEDIOS[m]['periodistas']) for m in medios)


def _asientos(pr: dict, conf: dict, rng) -> tuple:
    """(diarios en orden de asiento, {diario: periodista}, el que viene a reclamar o ''). La misma rueda da siempre lo mismo."""
    ruedas = pr.get('asientos')
    if not isinstance(ruedas, dict):
        ruedas = pr['asientos'] = {}
    clave = str(conf['clave']) + ':' + str(conf['fase'])
    guardada = ruedas.get(clave)
    if _asientos_validos(guardada):
        reclamo = guardada.get('reclamo')
        return guardada['medios'][:], guardada['gente'].copy(), reclamo if isinstance(reclamo, str) and reclamo in guardada['medios'] else ''
    anterior = pr.get('ultima_rueda')
    anterior = anterior if isinstance(anterior, list) else []
    candidatos = [m for m in MEDIOS if m not in anterior]
    if len(candidatos) < POR_RUEDA:
        candidatos = list(MEDIOS)
    edades = pr.get('visitas') if isinstance(pr.get('visitas'), dict) else {}
    orden = rng.sample(candidatos, len(candidatos))
    orden.sort(key=lambda m: edades.get(m) if type(edades.get(m)) is int else -1)
    molestos = [m for m in orden if pr['medios'][m]['trato'] <= TRATO_MALO]
    reclamo = min(molestos, key=lambda m: pr['medios'][m]['trato']) if molestos and conf.get('habla') != 'jugador' else ''      # se le reclama al técnico
    elegidos = ([reclamo] if reclamo else []) + [m for m in orden if m != reclamo][:POR_RUEDA - bool(reclamo)]
    rng.shuffle(elegidos)
    if elegidos[0] == reclamo:                                    # la primera pregunta es de otro
        elegidos.append(elegidos.pop(0))
    turno = pr.get('turno_rueda')
    turno = turno + 1 if type(turno) is int and turno >= 0 else 1
    gente = {}
    for m in elegidos:
        reg = pr['medios'][m]
        ultimo = reg.get('ultimo_periodista')
        cuentas = reg.get('visitas_periodistas')
        if not isinstance(cuentas, list) or len(cuentas) != len(MEDIOS[m]['periodistas']) or any(type(x) is not int or x < 0 for x in cuentas):
            cuentas = [0] * len(MEDIOS[m]['periodistas'])
        opciones = [i for i in range(len(cuentas)) if i != ultimo]
        rng.shuffle(opciones)
        elegido = min(opciones, key=lambda i: cuentas[i])
        cuentas[elegido] += 1
        reg.update(ultimo_periodista=elegido, visitas_periodistas=cuentas)
        gente[m] = elegido
        edades[m] = turno
    pr.update(ultima_rueda=elegidos[:], visitas=edades, turno_rueda=turno)
    ruedas[clave] = {'medios': elegidos[:], 'gente': gente.copy(), 'reclamo': reclamo}
    for vieja in list(ruedas)[:-_RUEDAS_RECORDADAS]:
        del ruedas[vieja]
    return elegidos, gente, reclamo


def presentes(conf: dict) -> list:
    """[(diario, número de periodista)] de los tres que están en la sala, de izquierda a derecha."""
    _normalizar(conf)
    return [(m, conf['gente'][m]) for m in conf['medios']]


def armar(estado: dict, conf: dict, ctx: dict, pregunta_motivo: dict, clave_banco: Optional[str] = None) -> dict:
    """Completa `conf` con la lista de preguntas de la rueda. La actual sigue siendo conf['pregunta']."""
    try:
        P = _P()
        fase, motivo, resultado = conf['fase'], conf['motivo'], conf.get('resultado')
        rng = random.Random(f"{conf['clave']}:{fase}:extra")
        grande = motivo in GRANDES
        total = 3 if grande else 2
        pr = _datos(estado)
        resuelta = pr.get('resuelta') if fase == 'post' else None
        if not (isinstance(resuelta, dict) and resuelta.get('clave') == conf['clave']):
            resuelta = None
        if resuelta and conf.get('habla') == 'jugador':      # la promesa se le recuerda al técnico
            conf.update(habla='dt', orador='', orador_id='', pregunta=pregunta_motivo,
                        jugador=ctx.get('jugador', '') if pregunta_motivo.get('usa_jugador') else '',
                        jugador_id=ctx.get('jugador_id', '') if pregunta_motivo.get('usa_jugador') else '')
        medios, gente, reclamo = _asientos(pr, conf, random.Random(f"{conf['clave']}:{fase}:asientos"))
        conf.update(medios=medios, gente=gente)
        lista = [dict(conf['pregunta'], jugador=conf.get('jugador', ''), jugador_id=conf.get('jugador_id', ''),
                      medio=medios[0], periodista=MEDIOS[medios[0]]['periodistas'][gente[medios[0]]], recuerda='')]
        vistas = {conf['pregunta']['texto']}

        def agregar(q: dict, medio: str = '', recuerda: str = '') -> bool:
            if len(lista) >= total or q['texto'] in vistas:
                return False
            vistas.add(q['texto'])
            usa = bool(q.get('usa_jugador'))
            ya = [p['medio'] for p in lista]
            medio = medio or min(medios, key=ya.count)                      # el que menos ha preguntado
            lista.append(dict(q, jugador=ctx.get('jugador', '') if usa else '',
                              jugador_id=ctx.get('jugador_id', '') if usa else '',
                              medio=medio, periodista=MEDIOS[medio]['periodistas'][gente[medio]], recuerda=recuerda))
            return True

        def uno_de(grupo: list, marcas: dict) -> bool:
            for q in rng.sample(grupo, len(grupo)):
                if agregar(_llenar(q, marcas)):
                    return True
            return False

        if fase == 'post':
            ctx_hoy = _racha_con_este_partido(ctx, resultado)
        else:
            ctx_hoy = ctx
        marcas = P._marcas(ctx_hoy, conf['club'], conf['rival'])
        if conf.get('habla') == 'jugador':
            grupo = P.BANCO_JUGADOR[resultado or 'pre']
            while uno_de(grupo, marcas):
                pass
        else:
            if resuelta:                                                    # (a) la promesa
                agregar(_de_promesa(rng, resuelta, marcas), recuerda=resuelta['frase'])
            if reclamo:
                q = rng.choice(BANCO_MEDIOS['mal_trato'])
                if agregar(_llenar(q, dict(marcas, medio=MEDIOS[reclamo]['nombre'])), medio=reclamo):
                    lista[-1]['reclamo'] = True
            try:    # pregunta sobre la deuda del rescate mientras debas
                from alpha_football import rescate as _RES
                preg_res = _RES.preguntas_prensa(estado)
                if preg_res:
                    agregar(_llenar(rng.choice(preg_res), marcas))
            except Exception as e_res:
                logger.error(f"prensa: no se pudo agregar pregunta de rescate: {e_res}")
            # (b) tu mercado: fichajes, ventas y negociaciones que se filtran (prensa_mercado)
            del_mercado = prensa_mercado.pregunta(estado, pr, f"{conf['clave']}:{fase}", conf['club']) if len(lista) < total else None
            if del_mercado:
                de = del_mercado.pop('de')
                if agregar(del_mercado):
                    lista[-1].update(de)
            # (b2) rendimiento individual: mal nivel, imparable, banco y memoria (prensa_rendimiento)
            rival_obj = P._buscar_equipo(estado, conf.get('rival_id')) if fase == 'pre' else None
            de_rend = prensa_rendimiento.pregunta(estado, pr, f"{conf['clave']}:{fase}", conf['club'], fase, rival_obj) if len(lista) < total else None
            if de_rend:
                de = de_rend.pop('de')
                if agregar(de_rend):
                    lista[-1].update(de)
            grupo, pct = _de_la_pelota(estado, resultado) if fase == 'post' else (None, 0)       # quién tuvo la pelota
            if grupo:
                uno_de(BANCO_MEDIOS[grupo], dict(marcas, posesion=pct))
            lujo = estado.get('lujo_partido') if fase == 'post' else None                      # los lujos del partido (fantasia.py)
            if lujo and uno_de(BANCO_MEDIOS.get(f"lujo_{lujo['tema']}_{'mio' if lujo['mio'] else 'rival'}", []),
                               dict(marcas, n=lujo['nombre'], truco=lujo['truco'], veces=lujo['veces'])) and lujo['mio']:
                lista[-1].update(jugador=lujo['nombre'], jugador_id=lujo['id'])                # lo que digas le llega a él
            if len(lista) < total:
                azar_propia = random.Random(f"{conf['clave']}:{fase}:propia")
                rueda = pr['asientos'][str(conf['clave']) + ':' + str(fase)]
                # en una copa manda cómo quedó la llave: ganar por penales no es «un empate»
                fase_banco = 'pre' if fase != 'post' else '' if clave_banco == 'campeon_sin_ganar' else clave_banco if clave_banco in ('gana', 'empata', 'pierde') else resultado
                propia = rueda.get('propia')
                if not isinstance(propia, dict):
                    usadas = pr.get('preguntas_diarios')
                    if not isinstance(usadas, dict):
                        usadas = pr['preguntas_diarios'] = {}
                    ya = {q['medio'] for q in lista}
                    candidatos = sorted(azar_propia.sample(medios, len(medios)), key=lambda m: m in ya)      # mejor quien no ha preguntado
                    for medio in candidatos:
                        banco = BANCO_DIARIOS.get(medio, {}).get(fase_banco, [])
                        if not isinstance(banco, list) or not banco:
                            continue
                        clave_usadas = medio + ':' + str(fase_banco)
                        vistos = usadas.get(clave_usadas)
                        vistos = vistos if isinstance(vistos, list) else []
                        disponibles = [i for i, q in enumerate(banco) if i not in vistos and _llenar(q, marcas)['texto'] not in vistas]
                        if not disponibles and all(i in vistos for i in range(len(banco))):
                            vistos = []
                            disponibles = [i for i, q in enumerate(banco) if _llenar(q, marcas)['texto'] not in vistas]
                        if disponibles:
                            indice = azar_propia.choice(disponibles)
                            propia = rueda['propia'] = {'medio': medio, 'fase': fase_banco, 'indice': indice}
                            usadas[clave_usadas] = vistos + [indice]
                            break
                if isinstance(propia, dict):
                    medio = propia.get('medio')
                    banco = BANCO_DIARIOS.get(medio, {}).get(propia.get('fase'), []) if isinstance(medio, str) and isinstance(propia.get('fase'), str) else []
                    indice = propia.get('indice')
                    if medio in medios and isinstance(banco, list) and type(indice) is int and 0 <= indice < len(banco):
                        if agregar(_llenar(banco[indice], marcas), medio=medio):
                            lista[-1]['propia'] = True
            propias = P.BANCO[motivo]['pre'] if fase == 'pre' else P._grupo_post(motivo, clave_banco)
            uno_de(propias, marcas)                                         # (b) otra del mismo motivo
            for grupo in _contextuales(estado, ctx_hoy, fase, resultado, motivo):     # (c) lo que también se cumple
                uno_de(grupo, marcas)
            while uno_de(propias, marcas):
                pass
        conf.update(preguntas=lista, i=0, dadas=[], grande=grande, cierre=None)
    except Exception as e:
        logger.error(f"prensa: no se pudieron armar las preguntas: {e}", exc_info=True)
    return conf


def _normalizar(conf: dict) -> dict:
    """Una conferencia vieja (o armada a mano) sin lista de preguntas vale como rueda de una sola."""
    if not isinstance(conf.get('preguntas'), list) or not conf['preguntas']:
        conf.update(preguntas=[dict(conf.get('pregunta') or {}, jugador=conf.get('jugador', ''),
                                    jugador_id=conf.get('jugador_id', ''), medio='serio',
                                    periodista=MEDIOS['serio']['periodistas'][0], recuerda='')],
                    i=0, dadas=[], grande=False, cierre=None)
    medios = conf.get('medios')
    medios = [m for m in medios if isinstance(m, str) and m in MEDIOS] if isinstance(medios, list) else []
    medios = list(dict.fromkeys(medios))[:POR_RUEDA]
    for q in conf['preguntas']:
        m = q.get('medio') if isinstance(q, dict) else None
        if isinstance(m, str) and m in MEDIOS and m not in medios and len(medios) < POR_RUEDA:
            medios.append(m)
    for m in ('serio', 'sensacionalista', 'aficion', *MEDIOS):
        if m not in medios and len(medios) < POR_RUEDA:
            medios.append(m)
    gente = conf.get('gente') if isinstance(conf.get('gente'), dict) else {}
    conf['medios'] = medios
    quien = {q.get('medio'): q.get('periodista') for q in conf['preguntas'] if isinstance(q, dict) and isinstance(q.get('medio'), str)}
    conf['gente'] = {}
    for m in medios:
        nombres = MEDIOS[m]['periodistas']
        conf['gente'][m] = gente[m] if type(gente.get(m)) is int and 0 <= gente[m] < len(nombres) else \
            nombres.index(quien[m]) if quien.get(m) in nombres else 0
    conf.setdefault('i', 0)
    conf.setdefault('dadas', [])
    conf.setdefault('cierre', None)
    conf.setdefault('grande', False)
    if not isinstance(conf.get('acum'), dict):
        conf['acum'] = {'moral': {}, 'real': {}, 'nombres': {}, 'pop': 0.0, 'aficion': 0.0, 'conf': 0, 'trato': {},
                        'rival': 0, 'rival_nombre': '', 'medio': 0, 'marcas': []}
    return conf


def _medio_actual(conf: dict) -> str:
    try:
        medio = conf['preguntas'][conf.get('i', 0)].get('medio')
    except (KeyError, IndexError, TypeError):
        medio = None
    return medio if isinstance(medio, str) and medio in MEDIOS else 'serio'


# ------------------------------------------------------------------ efectos con topes
def _moral(conf: dict, jugador, delta: int) -> int:
    """Mueve la moral de un jugador sin pasar el tope de la rueda; devuelve lo que de verdad cambió."""
    acum, k = conf['acum'], str(getattr(jugador, 'id', id(jugador)))
    previo = int(acum['moral'].get(k, 0))
    delta = _acotar(previo + int(delta), -_TOPE_MORAL, _TOPE_MORAL) - previo
    if not delta:
        return 0
    antes = int(jugador.moral)
    _P().mover_moral([jugador], delta)
    real = int(jugador.moral) - antes
    acum['moral'][k] = previo + delta
    acum['real'][k] = int(acum['real'].get(k, 0)) + real
    acum['nombres'][k] = _nombre_corto(jugador)
    return real


def _popularidad(estado: dict, delta: float, conf: Optional[dict] = None) -> float:
    try:
        from alpha_football import finanzas as F
        if conf is not None:
            previo = float(conf['acum']['pop'])
            delta = _acotar(previo + delta, -_TOPE_POP, _TOPE_POP) - previo
            conf['acum']['pop'] = previo + delta
        if not delta:
            return 0.0
        antes = F.popularidad(estado)
        real = round(F._cambiar_popularidad(estado, delta) - antes, 2)
        if conf is not None:
            conf['acum']['aficion'] = round(conf['acum']['aficion'] + real, 2)
        return real
    except Exception as e:
        logger.error(f"prensa: no se pudo mover la popularidad: {e}")
        return 0.0


def _confianza(estado: dict, delta: int, conf: Optional[dict] = None) -> int:
    try:
        from alpha_football import directiva as D
        if conf is not None:
            previo = int(conf['acum']['conf'])
            delta = _acotar(previo + delta, *_TOPE_CONF) - previo
            conf['acum']['conf'] = previo + delta
        if not delta:
            return 0
        antes = D.confianza(estado)
        estado['datos_carrera']['confianza'] = _acotar(antes + delta, 0, 100)
        return estado['datos_carrera']['confianza'] - antes
    except Exception as e:
        logger.error(f"prensa: no se pudo mover la confianza: {e}")
        return 0


def _mover_trato(estado: dict, conf: dict, medio: str, delta: int) -> int:
    previo = int(conf['acum']['trato'].get(medio, 0))
    delta = _acotar(previo + delta, -_TOPE_TRATO, _TOPE_TRATO) - previo
    if not delta:
        return 0
    conf['acum']['trato'][medio] = previo + delta
    reg = _datos(estado)['medios'][medio]
    antes = int(reg.get('trato', TRATO_INICIAL))
    reg['trato'] = _acotar(antes + delta, 0, 100)
    return reg['trato'] - antes


def _favorito(estado: dict, rival) -> int:
    from alpha_football import charla
    mi = estado.get('mi_equipo')
    return charla.favorito(mi, rival) if mi is not None and rival is not None else 0


def _objetivo(estado: dict, conf: dict):
    """El rival al que le llegan tus palabras: el de este partido (previa) o el siguiente."""
    P = _P()
    eq = P._buscar_equipo(estado, conf.get('rival_id')) if conf['fase'] == 'pre' else P._siguiente_rival(estado)
    return eq if eq is not None and getattr(eq, 'jugadores', None) else None


def _diferencia(conf: dict) -> int:
    try:
        gf, gc = str(conf.get('marcador') or '0-0').split('-')
        return int(gf) - int(gc)
    except ValueError:
        return 0


def _por_personalidad(estado: dict, conf: dict, tono: str) -> list:
    """[(jugador, cambio de moral)] que provoca el tono en tu plantel."""
    mi = estado.get('mi_equipo')
    jugadores = list(getattr(mi, 'jugadores', None) or [])
    post_perdido = conf['fase'] == 'post' and conf.get('resultado') == 'pierde'
    base, propios = 0, {}
    if tono == 'motivador':
        base, propios = 2, {'lider': 3, 'mercenario': 1, 'profesional': 1}
    elif tono == 'humilde':
        base, propios = 1, {'profesional': 2, 'polemico': 0}
        if conf['fase'] == 'pre' and _favorito(estado, _objetivo(estado, conf)) == 1:
            propios['polemico'] = -1
    elif tono == 'provocador':
        propios = {'polemico': 2, 'lider': 1, 'profesional': -1}
    elif tono == 'agresivo':
        propios = {'polemico': 2, 'lider': 1}
    elif tono == 'ironico':
        base, propios = 1, {'profesional': 0}
        if post_perdido and _diferencia(conf) <= -3:
            base, propios = -1, {}
    elif tono == 'diplomatico':
        base = 1
    res = [(j, propios.get(getattr(j, 'personalidad', ''), base)) for j in jugadores] if tono != 'elogioso' else []
    if tono == 'motivador' and _P()._contador(estado, 'derrotas_seguidas') >= 3:
        res = [(j, int(d / 2)) for j, d in res]
    if tono == 'elogioso' and mi is not None:
        figura = _P()._jugador_de(estado, conf)
        if figura is None:
            res = [(j, 1) for j in jugadores]
        else:
            from alpha_football import capitan
            from alpha_football.engine import _once_titular
            res = [(figura, 3)]
            cap = capitan.de(mi)
            if cap is not None and cap is not figura:
                res.append((cap, 1))
            celosos = [j for j in _once_titular(mi) if j is not figura and j.overall > figura.overall
                       and getattr(j, 'personalidad', '') in ('mercenario', 'polemico')]
            for j in sorted(celosos, key=lambda x: -x.overall)[:2]:
                res.append((j, -1))
    return res


# ------------------------------------------------------------------ responder
def responder(estado: dict, conferencia: Optional[dict] = None, tono: str = 'humilde') -> dict:
    """Aplica los efectos del tono en la pregunta actual y deja conf['respuesta']. No publica tu noticia (eso es
    al cerrar la rueda). Responder dos veces la misma pregunta no aplica nada más."""
    vacio = {'texto': '', 'efectos': []}
    try:
        P = _P()
        conf = conferencia if conferencia is not None else estado.get('prensa_overlay')
        if not conf or tono not in P.TONOS or tono not in (conf.get('pregunta') or {}).get('respuestas', {}):
            return vacio
        if conf.get('respuesta'):
            return conf['respuesta']
        _normalizar(conf)
        pr, mi, acum = _datos(estado), estado.get('mi_equipo'), conf['acum']
        club, rival = conf.get('club') or getattr(mi, 'nombre', 'tu club'), conf.get('rival', 'el rival')
        texto = conf['pregunta']['respuestas'][tono]
        del_mercado = bool(conf['pregunta'].get('mercado'))      # habla de fichajes: ni promete ganar ni pica al rival de hoy
        de_rend = bool(conf['pregunta'].get('rendimiento'))      # habla de rendimiento individual: sus propios efectos y memoria
        especial = del_mercado or de_rend
        medio, fase = _medio_actual(conf), conf['fase']
        post_perdido = fase == 'post' and conf.get('resultado') == 'pierde'
        primera = not conf['dadas']
        plantel = list(getattr(mi, 'jugadores', None) or [])
        antes = [int(j.moral) for j in plantel]
        efectos, marcas = [], acum['marcas']

        # memoria de tonos (cansancio) y contradicción dentro de la rueda
        anteriores = [t for rueda in pr['tonos'] for t in rueda]
        cansado = anteriores[-2:] == [tono, tono]
        dichos = [d['tono'] for d in conf['dadas']]
        contradice = ((tono in _BRAVOS and any(t in _PRUDENTES for t in dichos))
                      or (tono in _PRUDENTES and any(t in _BRAVOS for t in dichos)))
        if primera or not pr['tonos']:
            pr['tonos'].append([])
            del pr['tonos'][:-_RUEDAS_RECORDADAS]
        pr['tonos'][-1].append(tono)

        if primera:
            pr['ultimo_en_hablar'] = conf.get('habla') or 'dt'
            if fase == 'pre' and conf.get('declaracion') and mi is not None:
                if tono == 'diplomatico':           # responder con altura quita el golpe de las palabras del DT rival
                    efectos.append(f"Respondes con calma: las palabras de {conf['dt_rival']} no afectan a tu vestuario")
                else:
                    for j in plantel:
                        _moral(conf, j, P._MORAL_POR_DT_RIVAL)
                    efectos.append(f"Las palabras de {conf['dt_rival']} te cuestan {P._MORAL_POR_DT_RIVAL} de moral")
                citas = T.con_cita(estado, (conf['dt_rival'],), conf['declaracion'])
                P._publicar(estado, citas[0] if citas and random.Random(f"{conf['clave']}:dt").random() < .6 else
                            T.elegir(estado, 'rival_habla', n=conf['dt_rival'], a=rival),
                            f"{conf['dt_rival']}, entrenador de {rival}: «{conf['declaracion']}»", 2,
                            f"prensa:{conf['clave']}:dt", [mi, conf.get('rival_id')])

        # del mercado/rendimiento: solo se mueve la gente de la que hablas (aplicar) y, en mercado, el que elogias
        cambios = [] if de_rend or (del_mercado and not (tono == 'elogioso' and P._jugador_de(estado, conf) is not None)) else _por_personalidad(estado, conf, tono)
        if contradice:
            cambios = [(j, min(0, d)) for j, d in cambios]
        elif cansado:
            cambios = [(j, int(d / 2) if d > 0 else d) for j, d in cambios]
        reales = [_moral(conf, j, d) for j, d in cambios]
        subidos, bajados = sum(1 for d in reales if d > 0), sum(1 for d in reales if d < 0)
        if (not de_rend and tono == 'elogioso' and
                any(j is P._jugador_de(estado, conf) and d > 0 for (j, _), d in zip(cambios, reales))):
            efectos.append(f"Sube la moral de {_nombre_corto(P._jugador_de(estado, conf))}")
            if bajados:
                efectos.append("Hay celos en el vestuario")
        elif subidos and bajados:
            efectos.append("El vestuario se divide: unos suben la moral y otros la bajan")
        elif subidos:
            efectos.append("Sube la moral en tu plantel")
        elif bajados:
            efectos.append("Baja la moral en tu plantel")
        if cansado:
            efectos.append("Suena a lo de siempre")
            marcas.append('cansado')

        # el rival
        rival_delta, rival_nombre = 0, ''
        if tono in ('provocador', 'ironico') and not especial:
            objetivo = _objetivo(estado, conf)
            if objetivo is not None:
                delta = P._MORAL_RIVAL if tono == 'provocador' else P._MORAL_RIVAL_IRONICO
                crece = tono == 'provocador' and _favorito(estado, objetivo) == -1
                if crece:
                    delta = -delta
                rival_delta = _acotar(acum['rival'] + delta, -_TOPE_MORAL, _TOPE_MORAL) - acum['rival']
                rival_nombre = acum['rival_nombre'] = objetivo.nombre
                if rival_delta:
                    P._castigar(estado, objetivo, rival_delta)
                    acum['rival'] += rival_delta
                    efectos.append(f"{objetivo.nombre} es mejor y se motiva con tus palabras" if crece else
                                   f"Baja la moral de {objetivo.nombre} hasta que juegues contra ellos")
            elif tono == 'provocador':
                efectos.append("No te queda un rival al que provocar")

        aficion, directiva = 0.0, 0
        if tono == 'agresivo' and not especial:
            pr['tension'] = P.FACTOR_TENSION
            marcas.append('tarjetas')
            efectos.append("Más tarjetas en tu próximo partido, para los dos equipos")
            if post_perdido:
                directiva = _confianza(estado, -1, conf)
                efectos.append("La directiva no quiere broncas después de perder")
        elif especial:
            pass
        elif tono == 'diplomatico' and 'diplomatico' not in dichos:
            directiva = _confianza(estado, 1, conf)
            efectos.append("La directiva agradece la calma")
        elif tono == 'ironico' and post_perdido and _diferencia(conf) <= -3 and 'ironico' not in dichos:
            aficion = _popularidad(estado, -.6, conf)
            efectos.append("A nadie le hace gracia la broma")
        elif tono == 'evasivo':
            if post_perdido and 'evasivo' not in dichos:
                aficion = _popularidad(estado, -.3, conf)
                efectos.append("La gente quería una explicación")
            else:
                efectos.append("No dices nada que pueda traerte problemas")

        textos, a, d = prensa_mercado.aplicar(estado, conf, tono, _moral, _popularidad, _confianza)
        textos_r, a_r, d_r = prensa_rendimiento.aplicar(estado, conf, tono, _moral, _popularidad, _confianza)
        textos, a, d = textos + textos_r, a + a_r, d + d_r
        if especial and not textos and not efectos:
            efectos.append("No dices nada que pueda traerte problemas")
        efectos, aficion, directiva = textos + efectos, aficion + a, directiva + d

        # el medio que pregunta
        gusto = 4 if tono in MEDIOS[medio]['gustan'] else -5 if tono == 'evasivo' else -3 if tono in MEDIOS[medio]['molestan'] else 0
        if contradice:
            gusto -= 4
            marcas.append('contradice')
            efectos.append("Te contradices y lo anotan")
        movido = _mover_trato(estado, conf, medio, gusto)
        acum['medio'] += movido
        if movido:
            efectos.append(f"{MEDIOS[medio]['nombre']} queda {'más' if movido > 0 else 'menos'} a gusto contigo")

        # promesa: en la previa, si la frase dice que se va a ganar, hay que ganar ese partido
        promesa = not especial and promete(fase, tono, texto)
        if promesa:
            previa = pr.get('promesa')
            if not (isinstance(previa, dict) and previa.get('clave') == conf['clave'] and previa.get('tono') == 'provocador'):
                pr['promesa'] = {'clave': conf['clave'], 'tono': tono, 'frase': texto, 'rival': rival,
                                 'autor': conf.get('orador', '') if conf.get('habla') == 'jugador' else ''}
            marcas.append('promesa')
            efectos.append("Queda una promesa: ganar este partido")

        difs = [(int(j.moral) - a, _nombre_corto(j)) for j, a in zip(plantel, antes)]
        reacciones = {
            'plantel': round(sum(d for d, _n2 in difs) / len(difs), 1) if difs else 0.0,
            'contentos': [n for d, n in sorted(difs, key=lambda x: -x[0]) if d > 0][:3],
            'molestos': [n for d, n in sorted(difs, key=lambda x: x[0]) if d < 0][:3],
            'aficion': aficion, 'directiva': directiva, 'rival': rival_delta, 'rival_nombre': rival_nombre,
            'medio': movido, 'tarjetas': tono == 'agresivo' and not especial, 'promesa': promesa, 'cansado': cansado,
            'contradice': contradice}
        conf['respuesta'] = {'tono': tono, 'texto': texto, 'efectos': efectos}
        conf['dadas'].append({'tono': tono, 'texto': texto, 'efectos': efectos, 'reacciones': reacciones,
                              'pregunta': conf['pregunta']['texto'], 'medio': medio, 'jugador': conf.get('jugador', ''),
                              'mercado': del_mercado, 'rendimiento': de_rend})
        P._marcar_hecha(estado, conf['clave'], fase)
        if contradice:
            _repreguntar(conf)
        elif del_mercado:
            prensa_mercado.repreguntar(estado, conf, tono)
        return conf['respuesta']
    except Exception as e:
        logger.error(f"prensa: no se pudo responder la conferencia: {e}", exc_info=True)
        return vacio


def _repreguntar(conf: dict) -> None:
    """La siguiente pregunta pasa a ser sobre la contradicción (si no recuerda una promesa y habla el técnico)."""
    i = conf['i'] + 1
    if i >= len(conf['preguntas']) or conf['preguntas'][i].get('recuerda') or conf.get('habla') == 'jugador':
        return
    usadas = {q['texto'] for q in conf['preguntas']}
    if usadas & {q['texto'] for q in BANCO_MEDIOS['contradiccion']}:
        return
    rng = random.Random(f"{conf['clave']}:{conf['fase']}:contra")
    q = _llenar(rng.choice(BANCO_MEDIOS['contradiccion']), {'rival': conf.get('rival', 'el rival'),
                                                            'club': conf.get('club', '')})
    previa = conf['preguntas'][i]
    conf['preguntas'][i] = dict(q, jugador='', jugador_id='', medio=previa['medio'], periodista=previa['periodista'],
                                recuerda='')


# ------------------------------------------------------------------ pasar de pregunta y cerrar
def siguiente(estado: dict) -> bool:
    """True si quedan preguntas (deja la que toca como actual); False si la rueda terminó y ya está conf['cierre']."""
    try:
        conf = estado.get('prensa_overlay')
        if not conf:
            return False
        _normalizar(conf)
        if conf['cierre'] is not None:
            return False
        if conf.get('respuesta') is None:
            return True
        if conf['i'] + 1 < len(conf['preguntas']):
            conf['i'] += 1
            q = conf['preguntas'][conf['i']]
            conf.update(pregunta={k: q[k] for k in ('texto', 'respuestas', 'usa_jugador', 'mercado', 'rendimiento') if k in q},
                        jugador=q.get('jugador', ''), jugador_id=q.get('jugador_id', ''), respuesta=None)
            return True
        _cerrar(estado, conf)
        return False
    except Exception as e:
        logger.error(f"prensa: no se pudo pasar de pregunta: {e}", exc_info=True)
        return False


def _cuando(conf: dict) -> str:
    P, rival = _P(), conf.get('rival', 'el rival')
    if conf['fase'] == 'pre':
        return f"Antes del partido ante {rival} ({P.MOTIVO_TEXTO.get(conf['motivo'], 'Partido').lower()})"
    verbo = {'gana': "ganar", 'empata': "empatar", 'pierde': "perder"}[conf['resultado']]
    cuando = f"Tras {verbo} {conf['marcador']} ante {rival}"
    return f"{cuando} {conf['nota']}" if conf.get('nota') else cuando


def _cerrar(estado: dict, conf: dict) -> None:
    """Publica la única noticia de la rueda y arma conf['cierre']."""
    P, dadas, acum = _P(), conf['dadas'], conf['acum']
    if not dadas:
        conf['cierre'] = {}
        return
    fuerte = max(dadas, key=lambda d: P._IMPORTANCIA[d['tono']])          # a igualdad, la primera
    tono, medio = fuerte['tono'], fuerte['medio']
    mi = estado.get('mi_equipo')
    club = conf.get('club') or getattr(mi, 'nombre', 'tu club')
    rival_nombre = acum['rival_nombre'] or conf.get('rival', 'el rival')
    en_sala, habla = P.orador(estado, conf), conf.get('habla') or 'dt'
    es_jugador = habla == 'jugador' and bool(conf.get('orador'))
    quien = f"{conf['orador']}, jugador de {club}," if es_jugador else f"el DT de {club}"
    sujeto = conf['orador'] if es_jugador else f"El DT de {club}"
    corto = conf['orador'] if es_jugador else "El técnico"
    nivel = trato(estado)[medio]
    _normalizar(conf)
    periodista = MEDIOS[medio]['periodistas'][conf['gente'].get(medio, 0)]
    favorable = -1 if nivel <= TRATO_MALO else 1 if nivel >= TRATO_BUENO else 0
    extra_pop = 0.0
    if favorable:
        formas = (_TORCIDOS if favorable < 0 else _FAVORABLES)[tono]
        opciones = TITULARES.get(medio, {}).get('malo' if favorable < 0 else 'bueno', [])
        propio = not es_jugador and bool(opciones) and random.Random(f"{conf['clave']}:{conf['fase']}:titular").random() < .6
        lado = 'malo' if favorable < 0 else 'bueno'
        titular = (T.escoger(estado, f'{medio}_{lado}', opciones, q=sujeto, cortos={'q': "El técnico"}) if propio else
                   T.escoger(estado, f'{tono}_{lado}', formas, q=sujeto, cortos={'q': corto}))
        extra_pop = _popularidad(estado, -.5 if favorable < 0 else .3, conf)
    else:                                   # sin favoritismos: la mitad de las veces, tu propia frase entre comillas
        figura = fuerte.get('jugador', '') if tono == 'elogioso' else ''
        clave = 'mercado' if fuerte.get('mercado') else 'rendimiento' if fuerte.get('rendimiento') else 'elogio_a' if figura else tono
        citas = T.con_cita(estado, (sujeto, corto), fuerte['texto'])
        titular = (citas[0] if citas and random.Random(f"{conf['clave']}:{conf['fase']}:cita").random() < .5 else
                   T.elegir(estado, f'dice_{clave}', q=sujeto, p=rival_nombre, n=figura, cortos={'q': corto}))
    cuerpo = f"{_cuando(conf)}, {quien} dijo: «{fuerte['texto']}»"
    otras = [f"«{d['texto']}»" for d in dadas if d is not fuerte]
    if otras:
        cuerpo += " También dijo: " + " ".join(otras)
    if favorable:
        cuerpo += f" ({MEDIOS[medio]['nombre']}, {periodista})"
    P._publicar(estado, titular, cuerpo, P._IMPORTANCIA[tono], f"prensa:{conf['clave']}:{conf['fase']}",
                [mi, conf.get('rival_id')], [en_sala] if en_sala is not None else (),
                lamina='rueda_prensa', medio=medio, habla=habla if en_sala is not None else 'dt')
    n = len(getattr(mi, 'jugadores', None) or []) or 1
    reales = sorted(((d, acum['nombres'][k]) for k, d in acum['real'].items()), key=lambda x: -x[0])
    conf['cierre'] = {
        'titular': titular, 'medio': medio, 'periodista': periodista, 'favorable': favorable, 'cuerpo': cuerpo,
        'tonos': [d['tono'] for d in dadas],
        'reacciones': {
            'plantel': round(sum(d for d, _x in reales) / n, 1),
            'contentos': [x for d, x in reales if d > 0][:3], 'molestos': [x for d, x in reversed(reales) if d < 0][:3],
            'aficion': acum['aficion'], 'directiva': acum['conf'], 'rival': acum['rival'],
            'rival_nombre': acum['rival_nombre'], 'medio': acum['medio'], 'extra_titular': extra_pop,
            **{k: k in acum['marcas'] for k in ('tarjetas', 'promesa', 'cansado', 'contradice')}}}


def cerrar_pendiente(estado: dict) -> None:
    """Antes de abrir otra conferencia: la que quedó a medias publica lo que ya se dijo."""
    try:
        conf = estado.get('prensa_overlay')
        if conf and conf.get('dadas') and conf.get('cierre') is None:
            _normalizar(conf)
            _cerrar(estado, conf)
    except Exception as e:
        logger.error(f"prensa: no se pudo cerrar la conferencia pendiente: {e}", exc_info=True)


def saltar(estado: dict) -> None:
    """Cierra la conferencia. En un partido grande, saltarla (o dejarla a medias) enfría a los medios."""
    try:
        conf = estado.get('prensa_overlay')
        if not conf or not conf.get('clave'):
            estado.pop('prensa_overlay', None)
            return
        _normalizar(conf)
        if conf['cierre'] is None:
            if conf['grande'] and len(conf['dadas']) < len(conf['preguntas']):
                castigo = _CASTIGO_SALTAR if not conf['dadas'] else _CASTIGO_SALTAR // 2
                for medio in conf['medios']:
                    _mover_trato(estado, conf, medio, castigo)
            if any(q.get('recuerda') for q in conf['preguntas'][len(conf['dadas']):]):      # nadie la comentó
                _noticia_promesa(estado)
            if conf['dadas']:
                _cerrar(estado, conf)
        estado.pop('prensa_overlay', None)
        _P()._marcar_hecha(estado, conf['clave'], conf['fase'])
    except Exception as e:
        logger.error(f"prensa: no se pudo cerrar la conferencia: {e}", exc_info=True)
        estado.pop('prensa_overlay', None)


# ------------------------------------------------------------------ promesas
def vigente(estado: dict) -> Optional[dict]:
    """La promesa que espera su partido (None si no hay)."""
    try:
        p = ((estado.get('datos_carrera') or {}).get('prensa') or {}).get('promesa')
        return p if isinstance(p, dict) else None
    except Exception as e:
        logger.error(f"prensa: no se pudo leer la promesa: {e}")
        return None


def datos_del_partido(estado: dict, local, visitante, gl: int, gv: int, modo: str,
                      penales: Optional[str] = None) -> tuple:
    """(clave, resultado, avanza) del partido recién jugado, para resolver_promesa."""
    P = _P()
    clave = P._clave(estado, local, visitante, modo)
    es_local = P._es_mi(estado, local)
    gf, gc = (int(gl), int(gv)) if es_local else (int(gv), int(gl))
    resultado = 'gana' if gf > gc else 'pierde' if gf < gc else 'empata'
    avanza = None
    if modo == 'copa':
        avanza = P.situacion_copa(estado).get('avanza')
        if avanza is None and penales and gf == gc:          # partido único definido en la tanda (local-visitante)
            try:
                a, b = (int(x) for x in str(penales).split('-')[:2])
                avanza = (a > b) == es_local
            except ValueError:
                logger.error(f"prensa: tanda ilegible: {penales}")
    return clave, resultado, avanza


def resolver_promesa(estado: dict, clave: str, resultado: str, avanza: Optional[bool] = None) -> Optional[dict]:
    """Cumple o rompe la promesa de ese partido, una sola vez. Devuelve cómo quedó (None si no había)."""
    try:
        p = vigente(estado)
        if not p or p.get('clave') != clave:
            return None
        pr = _datos(estado)
        pr['promesa'] = None
        if avanza is not None:
            resultado = 'gana' if avanza else 'pierde'
        moral, pop, confianza = _PROMESA.get((p['tono'], resultado), (0, 0, 0))
        if moral:
            _P().mover_moral(getattr(estado.get('mi_equipo'), 'jugadores', None), moral)
        if pop:
            _popularidad(estado, pop)
        if confianza:
            _confianza(estado, confianza)
        pr['resuelta'] = dict(p, resultado={'gana': 'cumplida', 'pierde': 'rota'}.get(resultado, 'empate'), contada=False)
        return pr['resuelta']
    except Exception as e:
        logger.error(f"prensa: no se pudo resolver la promesa: {e}", exc_info=True)
        return None


def _noticia_promesa(estado: dict) -> None:
    """La noticia corta de una promesa que no se comentó en ninguna rueda."""
    r = _datos(estado).get('resuelta')
    if not r or r.get('resultado') == 'empate':
        return
    from alpha_football import noticias as _n
    mi = estado.get('mi_equipo')
    club = getattr(mi, 'nombre', 'tu club')
    if r['resultado'] == 'cumplida':
        titular, final = _n.titular(f"{club} cumple lo prometido", "Promesa cumplida"), "Y el equipo ganó."
    else:
        titular, final = _n.titular(f"{club} se queda con la promesa en la boca", "Promesa rota"), "No se cumplió."
    _P()._publicar(estado, titular, f"Antes del partido se escuchó: «{r['frase']}». {final}", 3,
                   f"prensa:{r['clave']}:promesa", [mi])


def tras_postpartido(estado: dict, clave: str, conf: Optional[dict]) -> None:
    """Si la promesa de este partido no sale en una rueda, sale como noticia (una sola vez)."""
    try:
        r = _datos(estado).get('resuelta')
        if not r or r.get('clave') != clave or r.get('contada'):
            return
        r['contada'] = True
        if not (conf and any(q.get('recuerda') for q in conf.get('preguntas') or [])):
            _noticia_promesa(estado)
    except Exception as e:
        logger.error(f"prensa: no se pudo contar la promesa: {e}", exc_info=True)


# ------------------------------------------------------------------ aviso antes de responder
def pistas(estado: dict, conf: dict, tono: str) -> list:
    """Hasta 3 avisos cortos, sin cifras, de lo que puede pasar si respondes en ese tono."""
    try:
        medio, fase = _medio_actual(conf), conf.get('fase')
        dichos = [d['tono'] for d in conf.get('dadas') or []]
        anteriores = [t for rueda in _datos(estado)['tonos'] for t in rueda]
        res, riesgos = [], []
        del_mercado = bool((conf.get('pregunta') or {}).get('mercado'))
        de_rend = bool((conf.get('pregunta') or {}).get('rendimiento'))
        especial = del_mercado or de_rend
        if del_mercado:
            res += prensa_mercado.pista(conf, tono)
        if de_rend:
            res += prensa_rendimiento.pista(conf, tono)
        if not especial and promete(fase, tono, ((conf.get('pregunta') or {}).get('respuestas') or {}).get(tono, '')):
            res.append("Prometes ganar")
        if (tono in _BRAVOS and any(t in _PRUDENTES for t in dichos)) or \
                (tono in _PRUDENTES and any(t in _BRAVOS for t in dichos)):
            riesgos.append("Riesgo: te contradices")
        if tono == 'provocador' and not especial:
            objetivo = _objetivo(estado, conf)
            if objetivo is not None and _favorito(estado, objetivo) == -1:
                riesgos.append("Riesgo: el rival es mejor")
        if tono == 'agresivo' and not especial:
            riesgos.append("Riesgo: más tarjetas")
        if anteriores[-2:] == [tono, tono]:
            riesgos.append("Suena a lo de siempre")
        if tono in MEDIOS[medio]['gustan']:
            gusto = f"Le gusta a {MEDIOS[medio]['nombre']}"
        elif tono == 'evasivo' or tono in MEDIOS[medio]['molestan']:
            gusto = f"Le molesta a {MEDIOS[medio]['nombre']}"
        else:
            gusto = ''
        plantel = {'motivador': "Anima al plantel, más a los líderes", 'humilde': "Le gusta a los profesionales",
                   'provocador': "Le gusta a los polémicos", 'agresivo': "Le gusta a los polémicos",
                   'ironico': "Pincha un poco al rival", 'diplomatico': "Calma a la directiva",
                   'elogioso': "Ojo con los celos", 'evasivo': "El vestuario ni se entera"}[tono]
        if del_mercado:
            elogia = tono == 'elogioso' and _P()._jugador_de(estado, conf) is not None
            plantel = plantel if elogia else '' if res else "El vestuario ni se entera"
        elif de_rend:
            plantel = '' if res else "El vestuario ni se entera"
        return [x for x in res + riesgos + [gusto, plantel] if x][:3]
    except Exception as e:
        logger.error(f"prensa: no se pudieron armar las pistas: {e}")
        return []
