# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Logros del DT (v0.4.25.0: de 9 a 29 hitos; v0.4.27.0: 31; v0.6.0.3: 60, con categoría y progreso).
Hitos de la carrera. Cada uno que se desbloquea queda en `datos_carrera['logros']` y publica una noticia
'logro' de importancia 5 con un botón que abre HISTORIAL DE CARRERA. Lógica pura sobre `estado`: nada de pygame
(el overlay vive en ui/career_screen.py).

    datos_carrera['logros'] = {'obtenidos': {id: {'temporada', 'jornada'}},
                               'contadores': {'pj', 'racha', 'clasicos_seguidos', 'victorias', 'invicto',
                                              'derrotas_seguidas', 'sin_ganar', 'porteria_cero',
                                              'visitante_ganados', 'tandas'},
                               'revision': versión con la que ya se repasó la partida}
    datos_carrera['capitania'] = {'partidos': {id: n}, 'trofeos': {id: n}, 'formados': n}   (solo se lee)
"""
from __future__ import annotations

import logging
import re
import unicodedata
from typing import Optional

logger = logging.getLogger(__name__)

# (id, título, descripción)
LOGROS = [
    ('titulo_liga', "Campeón de liga", "Gana un título de liga."),
    ('bicampeon', "Bicampeón", "Gana 2 títulos de liga."),
    ('tricampeon', "Tricampeón", "Gana 3 títulos de liga."),
    ('final_continental', "Final continental", "Llega a una final de copa internacional."),
    ('campeon_continental', "Campeón continental", "Gana la copa internacional de tu continente."),
    ('rey_continental', "Rey Continental", "Gana la Champions y la Libertadores."),        # v0.4.27.0
    ('el_alpha', "El Alpha", "Gana la Copa Intercontinental."),                          # v0.4.27.0
    ('balon_oro', "Balón de Oro en casa", "Un jugador de tu club gana el Balón de Oro."),
    ('pj_50', "50 partidos", "Dirige 50 partidos oficiales (liga y copa)."),
    ('pj_100', "100 partidos", "Dirige 100 partidos oficiales (liga y copa)."),
    ('pj_200', "200 partidos", "Dirige 200 partidos oficiales (liga y copa)."),
    ('pj_300', "300 partidos", "Dirige 300 partidos oficiales (liga y copa)."),
    ('pj_500', "500 partidos", "Dirige 500 partidos oficiales (liga y copa)."),
    ('victorias_50', "50 victorias", "Gana 50 partidos oficiales."),
    ('victorias_100', "100 victorias", "Gana 100 partidos oficiales."),
    ('racha_5', "Cinco de cinco", "Gana 5 partidos oficiales seguidos."),
    ('racha_8', "Racha de ocho", "Gana 8 partidos oficiales seguidos."),
    ('racha_12', "Imparable", "Gana 12 partidos oficiales seguidos."),
    ('invicto_10', "Diez sin perder", "Pasa 10 partidos oficiales seguidos sin perder."),
    ('invicto_20', "La muralla", "Pasa 20 partidos oficiales seguidos sin perder."),
    ('manita', "La manita", "Gana un partido oficial por 5 goles de diferencia o más."),
    ('muro_5', "El muro", "Deja la portería a cero en 5 partidos oficiales seguidos."),
    ('viajero_5', "Ganador de visitante", "Gana 5 partidos oficiales seguidos como visitante."),
    ('salvado', "Salvado sobre la hora", "Sal de la zona de descenso en la última jornada de la liga."),
    ('clasicos_3', "Dueño del clásico", "Gana 3 clásicos seguidos."),
    ('clasicos_5', "Rey de los clásicos", "Gana 5 clásicos seguidos."),
    ('fichaje_84', "Fichaje de lujo", "Ficha a un jugador de media 84 o más."),
    ('goleador_30', "Goleador de 30", "Que uno de tus jugadores marque 30 goles en una temporada."),
    ('millonario', "Caja fuerte", "Junta 550 millones de dólares en la caja del club."),
    ('temporadas_5', "Cinco temporadas", "Completa 5 temporadas al frente del club."),
    ('temporadas_10', "Una década", "Completa 10 temporadas al frente del club."),
    # v0.6.0.3
    ('ascenso', "El ascensor va para arriba", "Sube a primera división."),
    ('campeon_segunda', "Rey del potrero", "Gana la segunda división."),
    ('copa_nacional', "Copa en casa", "Gana la copa nacional."),
    ('doblete', "Doblete", "Gana la liga de primera y la copa nacional la misma temporada."),
    ('triplete', "Triplete, y que lloren", "Gana liga, copa nacional y copa internacional la misma temporada."),
    ('invicto_liga', "Ni un rasguño", "Gana la liga de primera sin perder un partido."),
    ('titulo_dos_clubes', "Trotamundos con trofeo", "Gana títulos con dos clubes distintos."),
    ('victorias_200', "200 victorias", "Gana 200 partidos oficiales."),
    ('pj_750', "750 partidos", "Dirige 750 partidos oficiales (liga y copa)."),
    ('tanda_1', "Sangre fría", "Gana una tanda de penales en un partido oficial."),
    ('tanda_5', "Dueño de los doce pasos", "Gana 5 tandas de penales en partidos oficiales."),
    ('remontada', "Esto no se acaba hasta que se acaba", "Gana un partido oficial que perdías por dos goles."),
    ('clasico_goleada', "Baile en el clásico", "Gana un clásico por 3 goles de diferencia o más."),
    ('debut_canterano', "Se lo dije a mi tía", "Haz debutar a un canterano tuyo."),
    ('canteranos_5', "Jardín de infantes", "Pon cinco canteranos en el once de un partido oficial."),
    ('canterano_80', "Hecho en casa", "Un canterano tuyo llega a 80 de media."),
    ('capitan_trofeo', "¡Arriba, capitán!", "Tu capitán levanta un trofeo."),
    ('capitan_50', "La cinta ya es suya", "Un mismo capitán llega a 50 partidos."),
    ('capitan_formado', "Fábrica de líderes", "Un capitán tuyo se hace líder con la cinta."),
    ('capitan_alpha', "Manda hasta en el bus", "Tu capitán es Líder ALPHA después de 10 partidos con la cinta."),
    ('ciudad_3', "Ya no huele a potrero", "Lleva la ciudad deportiva al nivel 3."),
    ('ciudad_5', "La envidia del barrio", "Lleva la ciudad deportiva al nivel 5."),
    ('estadio_5', "Coloso con goteras nuevas", "Lleva el estadio al nivel 5."),
    ('padrino_cemento', "Padrino de cemento", "Ponle tu nombre a tu estadio."),
    ('marcas_80', "Hasta las ollas patrocinan", "Alcanza 80 de reputación comercial."),
    ('sube_escalon', "Ya no cabemos en el bus", "Haz que tu club suba un escalón de tamaño."),
    ('club_grande', "El barrio nos queda chico", "Lleva a Grande a un club que tomaste más abajo."),
    ('club_gigante', "De la tienda de la esquina al mundo", "Lleva a Gigante a un club que tomaste De barrio o Modesto."),
    ('cinco_pilares', "La mesa no cojea", "Toma un club que no sea grande y sube sus cinco pilares a 60."),
    ('historia_1', "Había una vez", "Termina una historia."),
    ('historias_12', "La biblioteca completa", "Termina las 12 historias."),
    ('platino', "Ya no queda nada", "Consigue todos los demás logros."),
]
NOMBRE_METAL = {'bronce': "Bronce", 'plata': "Plata", 'oro': "Oro", 'platino': "Platino"}      # de menor a mayor
_METAL_IDS = {
    'bronce': ('pj_50', 'victorias_50', 'racha_5', 'invicto_10', 'manita', 'muro_5', 'viajero_5', 'salvado', 'tanda_1',
               'remontada', 'clasico_goleada', 'debut_canterano', 'canteranos_5', 'capitan_trofeo', 'sube_escalon',
               'ciudad_3', 'historia_1', 'fichaje_84', 'padrino_cemento'),
    'plata': ('titulo_liga', 'final_continental', 'pj_100', 'pj_200', 'victorias_100', 'racha_8', 'clasicos_3',
              'clasicos_5', 'goleador_30', 'millonario', 'temporadas_5', 'ascenso', 'campeon_segunda', 'copa_nacional',
              'tanda_5', 'canterano_80', 'capitan_50', 'capitan_formado', 'capitan_alpha', 'marcas_80'),
    'oro': ('bicampeon', 'tricampeon', 'campeon_continental', 'rey_continental', 'el_alpha', 'balon_oro', 'pj_300',
            'pj_500', 'pj_750', 'victorias_200', 'racha_12', 'invicto_20', 'doblete', 'triplete', 'invicto_liga',
            'titulo_dos_clubes', 'temporadas_10', 'ciudad_5', 'estadio_5', 'club_grande', 'club_gigante',
            'cinco_pilares', 'historias_12'),
    'platino': ('platino',),
}
METALES = {i: m for m, ids in _METAL_IDS.items() for i in ids}


def metal(logro_id: str) -> str:
    return METALES.get(logro_id, 'bronce')
_CATEGORIAS = {
    'titulos': ('titulo_liga', 'bicampeon', 'tricampeon', 'final_continental', 'campeon_continental', 'rey_continental',
                'el_alpha', 'ascenso', 'campeon_segunda', 'copa_nacional', 'doblete', 'triplete', 'invicto_liga',
                'titulo_dos_clubes', 'platino'),
    'partidos': ('pj_50', 'pj_100', 'pj_200', 'pj_300', 'pj_500', 'pj_750', 'victorias_50', 'victorias_100',
                 'victorias_200', 'racha_5', 'racha_8', 'racha_12', 'invicto_10', 'invicto_20', 'manita', 'muro_5',
                 'viajero_5', 'salvado', 'clasicos_3', 'clasicos_5', 'clasico_goleada', 'tanda_1', 'tanda_5',
                 'remontada'),
    'plantel': ('balon_oro', 'fichaje_84', 'goleador_30', 'debut_canterano', 'canteranos_5', 'canterano_80',
                'capitan_trofeo', 'capitan_50', 'capitan_formado', 'capitan_alpha'),
    'club': ('millonario', 'temporadas_5', 'temporadas_10', 'ciudad_3', 'ciudad_5', 'estadio_5', 'padrino_cemento',
             'marcas_80',
             'sube_escalon', 'club_grande', 'club_gigante', 'cinco_pilares'),
    'historias': ('historia_1', 'historias_12'),
}
CATEGORIA = {i: cat for cat, ids in _CATEGORIAS.items() for i in ids}
_INFO = {i: (titulo, desc) for i, titulo, desc in LOGROS}
# (logro, contador, umbral): se desbloquea cuando el contador llega al umbral
_UMBRALES = (('pj_50', 'pj', 50), ('pj_100', 'pj', 100), ('pj_200', 'pj', 200), ('pj_300', 'pj', 300),
             ('pj_500', 'pj', 500), ('victorias_50', 'victorias', 50), ('victorias_100', 'victorias', 100),
             ('racha_5', 'racha', 5), ('racha_8', 'racha', 8), ('racha_12', 'racha', 12),
             ('invicto_10', 'invicto', 10), ('invicto_20', 'invicto', 20), ('muro_5', 'porteria_cero', 5),
             ('viajero_5', 'visitante_ganados', 5), ('clasicos_3', 'clasicos_seguidos', 3),
             ('clasicos_5', 'clasicos_seguidos', 5), ('victorias_200', 'victorias', 200), ('pj_750', 'pj', 750),
             ('tanda_1', 'tandas', 1), ('tanda_5', 'tandas', 5))
_CONTADORES = ('pj', 'racha', 'clasicos_seguidos', 'victorias', 'invicto', 'derrotas_seguidas', 'sin_ganar',
               'porteria_cero', 'visitante_ganados', 'tandas')
_DIFERENCIA_MANITA = 5
_MEDIA_LUJO = 84
_GOLES_GOLEADOR = 30
_CAJA_MILLONARIO = 550_000_000          # v0.4.27.0: antes 1.000 M
_DIFERENCIA_CLASICO = 3
_CANTERANOS_ONCE = 5
_REVISION = 2                           # v0.6.0.3: la primera pasada de una partida reconoce lo ya cumplido
_ACCION = {'pantalla': 'career_screen', 'texto': "VER LOGROS"}


def _con_copas(texto: str) -> str:
    """La descripción con los nombres de copa que puso el editor."""
    from alpha_football.paises import COPAS_DEFECTO, nombre_copa
    for tipo, fijo in COPAS_DEFECTO.items():
        texto = texto.replace(fijo, nombre_copa(tipo))
    return texto


def logros(estado: dict) -> dict:
    """datos_carrera['logros'], creado y completado si falta (guardados viejos)."""
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    est = dc.get('logros')
    if not isinstance(est, dict):
        est = dc['logros'] = {}
    if not isinstance(est.get('obtenidos'), dict):
        est['obtenidos'] = {}
    if not isinstance(est.get('contadores'), dict):
        est['contadores'] = {}
    for clave in _CONTADORES:
        try:
            est['contadores'][clave] = int(est['contadores'].get(clave) or 0)
        except (TypeError, ValueError):
            est['contadores'][clave] = 0
    return est


def desbloquear(estado: dict, logro_id: str, temporada: Optional[int] = None,
                jornada: Optional[int] = None, avisar: bool = True) -> Optional[dict]:
    """Marca el logro como obtenido y publica su noticia. None si ya estaba o no existe."""
    info = _INFO.get(logro_id)
    if info is None:
        return None
    est = logros(estado)
    if logro_id in est['obtenidos']:
        return None
    liga = estado.get('liga')
    t = int(temporada if temporada is not None else (estado.get('temporada', 1) or 1))
    j = int(jornada if jornada is not None else (getattr(liga, 'jornada_actual', 0) or 0))
    est['obtenidos'][logro_id] = {'temporada': t, 'jornada': j}
    if not avisar:
        _el_platino(estado, t, j, avisar)
        return {'tipo': 'logro', 'logro': logro_id}
    titulo, descripcion = info
    _encolar(estado, logro_id, metal(logro_id), titulo, _con_copas(descripcion))
    try:
        from alpha_football import noticias
        noticia = noticias.publicar(estado, 'logro', f"Logro: {titulo}", descripcion, importancia=5,
                                    accion=dict(_ACCION), clave=f"logro:{logro_id}", temporada=t, jornada=j)
    except Exception as e:
        # el logro ya quedó guardado: solo falta la noticia, que no debe tumbar el cierre del partido
        logger.error(f"logros: no se pudo publicar la noticia de {logro_id}: {e}", exc_info=True)
        noticia = {'tipo': 'logro', 'logro': logro_id}
    _el_platino(estado, t, j, avisar)
    return noticia


def _todo_lo_demas(estado: dict) -> bool:
    obtenidos = logros(estado)['obtenidos']
    return all(i in obtenidos for i in _INFO if i != 'platino')


def _el_platino(estado: dict, temporada: int, jornada: int, avisar: bool) -> None:
    """El platino cae solo, justo después del último que faltaba."""
    if 'platino' not in logros(estado)['obtenidos'] and _todo_lo_demas(estado):
        desbloquear(estado, 'platino', temporada, jornada, avisar)


def _encolar(estado: dict, logro_id: str, de_que: str, titulo: str, descripcion: str) -> None:
    """La fila del trofeo emergente (ui/trofeo_emergente). Vive en el estado y no se guarda en la partida."""
    estado.setdefault('trofeos_cola', []).append(
        {'id': logro_id, 'metal': de_que, 'titulo': titulo, 'descripcion': descripcion})


def _publicar_resumen(estado: dict, ids: list, temporada: Optional[int], jornada: Optional[int]) -> None:
    """Una sola noticia para los logros que se reconocen de golpe en una partida ya empezada."""
    mejor = max((metal(i) for i in ids), key=list(NOMBRE_METAL).index)
    _encolar(estado, 'retro', mejor, f"{len(ids)} trofeos reconocidos", "Lo que ya habías hecho ahora cuenta.")
    try:
        from alpha_football import noticias
        ob = logros(estado)['obtenidos'][ids[0]]
        noticias.publicar(estado, 'logro', f"Logros reconocidos: {len(ids)} de tu carrera",
                          "Lo que ya habías hecho ahora cuenta: " + ", ".join(_INFO[i][0] for i in ids) + ".",
                          importancia=5, accion=dict(_ACCION), clave="logro:retro",
                          temporada=ob['temporada'] if temporada is None else temporada,
                          jornada=ob['jornada'] if jornada is None else jornada)
    except Exception as e:
        logger.error(f"logros: no se pudo publicar el resumen: {e}", exc_info=True)


def _fuera_de_carrera(estado: dict) -> bool:
    return bool(estado.get('torneo_libre') or estado.get('reto_partido'))       # la Copa Alpha y los retos van aparte


def _es_mi(estado: dict, equipo) -> bool:
    mi = estado.get('mi_equipo')
    return mi is not None and equipo is not None and (
        equipo is mi or getattr(equipo, 'id', None) == getattr(mi, 'id', -1))


def _posicion(liga, mi) -> int:
    """Puesto en la tabla (puntos, diferencia, goles a favor); 0 si el club no está."""
    tabla = sorted(getattr(liga, 'equipos', []) or [],
                   key=lambda x: (getattr(x, 'puntos', 0), getattr(x, 'gf', 0) - getattr(x, 'gc', 0),
                                  getattr(x, 'gf', 0)), reverse=True)
    return next((i + 1 for i, x in enumerate(tabla) if x.id == mi.id), 0)


def _salvado(estado: dict, pos_antes: Optional[int]) -> bool:
    """Última jornada de la 1ª división: entraba en los dos últimos puestos y termina fuera de ellos."""
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    if liga is None or mi is None or pos_antes is None or getattr(liga, 'division', 1) != 1:
        return False
    jugadas = [p.jornada for p in getattr(liga, 'calendario', []) or [] if getattr(p, 'jugado', False)]
    if not jugadas or max(jugadas) != int(getattr(liga, 'num_jornadas', 0) or 0):
        return False
    n = len(liga.equipos)
    pos = _posicion(liga, mi)
    return bool(pos) and int(pos_antes) >= n - 1 and pos <= n - 2


def registrar_partido(estado: dict, local, visitante, gl: int, gv: int, modo: str,
                      pos_antes: Optional[int] = None, eventos: Optional[list] = None, ctx=None,
                      penales: Optional[str] = None) -> list:
    """Cuenta un partido oficial del user (liga o copa) y devuelve los ids desbloqueados con él.
    `pos_antes` = puesto de liga antes del partido (para 'salvado'); `eventos` y `ctx` son los del partido
    (remontada y once de canteranos) y `penales` el marcador de la tanda, local-visitante."""
    nuevos: list = []
    try:
        if modo not in ('liga', 'copa') or estado.get('mi_equipo') is None or _fuera_de_carrera(estado):
            return nuevos
        if logros(estado).get('revision') != _REVISION:
            revisar(estado)
        es_local = _es_mi(estado, local)
        gf, gc = (int(gl), int(gv)) if es_local else (int(gv), int(gl))
        gano = gf > gc
        c = logros(estado)['contadores']
        c['pj'] += 1
        c['victorias'] += 1 if gano else 0
        c['racha'] = c['racha'] + 1 if gano else 0              # un empate o una derrota corta la racha
        c['invicto'] = c['invicto'] + 1 if gf >= gc else 0
        c['derrotas_seguidas'] = c['derrotas_seguidas'] + 1 if gf < gc else 0
        c['sin_ganar'] = 0 if gano else c['sin_ganar'] + 1
        c['porteria_cero'] = c['porteria_cero'] + 1 if gc == 0 else 0
        if not es_local:                                         # solo los partidos de visitante cuentan para esta racha
            c['visitante_ganados'] = c['visitante_ganados'] + 1 if gano else 0
        tanda = re.findall(r'\d+', str(penales or ''))
        if len(tanda) == 2 and int(tanda[0]) != int(tanda[1]) and (int(tanda[0]) > int(tanda[1])) == es_local:
            c['tandas'] += 1
        from alpha_football.data.clasicos import es_clasico
        clasico = es_clasico(local, visitante)
        if clasico:                                              # los partidos que no son clásico no tocan la cuenta
            c['clasicos_seguidos'] = c['clasicos_seguidos'] + 1 if gano else 0
        candidatos = [i for i, contador, umbral in _UMBRALES if c[contador] >= umbral]
        if gf - gc >= _DIFERENCIA_MANITA:
            candidatos.append('manita')
        if modo == 'liga' and _salvado(estado, pos_antes):
            candidatos.append('salvado')
        if clasico and gf - gc >= _DIFERENCIA_CLASICO:
            candidatos.append('clasico_goleada')
        if gano and _peor_diferencia(eventos, local, es_local) <= -2:
            candidatos.append('remontada')
        if ctx is not None and _canteranos_titulares(estado, ctx, 'l' if es_local else 'v') >= _CANTERANOS_ONCE:
            candidatos.append('canteranos_5')
        for logro_id in candidatos:
            if desbloquear(estado, logro_id):
                nuevos.append(logro_id)
    except Exception as e:
        logger.error(f"logros: no se pudo registrar el partido: {e}", exc_info=True)
    return nuevos


def _normal(texto) -> str:
    return unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode().lower()


def _es_final(texto) -> bool:
    """'Final', 'Finalista', 'Subcampeón' o 'Campeón' sí; 'Semifinal' y el resto no."""
    return bool(re.search(r'\bfinal(ista)?\b|campe', _normal(texto)))


def _es_campeon(texto) -> bool:
    """'Campeón' sí; 'Subcampeón', 'Finalista' y el resto no."""
    return bool(re.search(r'\bcampe', _normal(texto)))


def _hay_fichaje_de_lujo(estado: dict) -> bool:
    """Una compra tuya (propio, con tu club de destino) de media >= 84 EN EL MOMENTO de fichar: lee el historial de
    pases, que guarda la media de entonces; un jugador que llegó con 80 y creció no cuenta. Un guardado viejo sin
    historial no lo desbloquea hasta el próximo fichaje."""
    clubes = _mis_clubes(estado)
    historial = (estado.get('datos_carrera') or {}).get('historial_pases') or []
    return any(
        isinstance(p, dict) and p.get('propio') and str(p.get('a')) in clubes
        and int(p.get('media', 0) or 0) >= _MEDIA_LUJO for p in historial)


def _peor_diferencia(eventos: Optional[list], local, es_local: bool) -> int:
    """Lo más abajo que estuvo tu marcador durante el partido."""
    diferencia = peor = 0
    for ev in sorted((e for e in eventos or [] if e.get('tipo') == 'gol'), key=lambda e: e.get('minuto', 0)):
        lado = ev.get('lado') or ('l' if ev.get('equipo_id') == getattr(local, 'id', None) else 'v')
        diferencia += 1 if (lado == 'l') == es_local else -1
        peor = min(peor, diferencia)
    return peor


def _canteranos_titulares(estado: dict, ctx, lado: str) -> int:
    mios = _mis_clubes(estado)
    return sum(1 for k, j in ctx.jugadores.items()
               if ctx.lado_jugador.get(k) == lado and ctx.entrada.get(k) == 0 and getattr(j, 'canterano', '') in mios)


def _historial(estado: dict) -> list:
    return [h for h in (estado.get('historial') or []) if isinstance(h, dict)]


def _dc(estado: dict) -> dict:
    return estado.get('datos_carrera') or {}


def _mis_clubes(estado: dict) -> set:
    return {c for c in [getattr(estado.get('mi_equipo'), 'nombre', None)] + [h.get('equipo') for h in _historial(estado)] if c}


def _fichas_album(estado: dict) -> list:
    return [f for f in ((_dc(estado).get('album') or {}).get('jugadores') or {}).values() if isinstance(f, dict)]


def _momentos(estado: dict, tipo: str) -> list:
    return [m for m in (_dc(estado).get('momentos') or {}).get('lista') or [] if m.get('tipo') == tipo]


def _marcas_album(estado: dict, codigo: str) -> set:
    """Temporadas en que alguien de tu plantel tiene anotado ese título."""
    return {int(t.partition(':')[0]) for f in _fichas_album(estado) for t in f.get('tit') or []
            if t.partition(':')[2] == codigo}


def _subio_al_cerrar(estado: dict, h: dict) -> bool:
    anotada = (_dc(estado).get('ascendidos') or {}).get(h.get('equipo'))
    return anotada is not None and anotada == int(h.get('temporada', 0) or 0) + 1


def _palmares(estado: dict) -> set:
    """{(temporada, 'liga'|'liga2'|'copa_nacional'|'internacional'|'intercontinental', club)} de todo lo que quedó
    guardado de tu carrera. Los registros viejos no dicen la división: la delatan el álbum, los momentos o el ascenso."""
    titulos = set()
    for m in _momentos(estado, 'titulo'):
        cod = str(m.get('codigo') or '')
        cod = 'internacional' if cod in ('champions', 'libertadores') else cod
        titulos.add((int(m.get('temporada_de') or m.get('temporada') or 0), cod, str(m.get('club') or '')))
    segundas = _marcas_album(estado, 'liga2') | {t for t, cod, _c in titulos if cod == 'liga2'}
    continentales = _dc(estado).get('campeones_copas') or []
    for h in _historial(estado):
        t, club = int(h.get('temporada', 0) or 0), str(h.get('equipo') or '')
        if h.get('pos') == 1:
            division = h.get('division') or (2 if t in segundas or _subio_al_cerrar(estado, h) else 1)
            titulos.add((t, 'liga2' if division == 2 else 'liga', club))
        if _es_campeon(h.get('libertadores')) or club and any(
                c.get('temporada') == t and club in (c.get('champions'), c.get('libertadores')) for c in continentales):
            titulos.add((t, 'internacional', club))
    for c in _dc(estado).get('titulos_copa_nacional') or []:
        titulos.add((int(c.get('temporada', 0) or 0), 'copa_nacional', str(c.get('club') or '')))
    return titulos


def _temporadas_con(estado: dict, codigo: str) -> set:
    return {t for t, cod, _c in _palmares(estado) if cod == codigo}


def _titulos_de_liga(estado: dict) -> int:
    """Ligas de primera ganadas; la segunda no cuenta."""
    titulos = _palmares(estado)
    return sum(1 for h in _historial(estado) if h.get('pos') == 1
               and (int(h.get('temporada', 0) or 0), 'liga', str(h.get('equipo') or '')) in titulos)


def _doblete(estado: dict) -> set:
    return _temporadas_con(estado, 'liga') & _temporadas_con(estado, 'copa_nacional')


def _liga_invicta(estado: dict) -> bool:
    primeras = _temporadas_con(estado, 'liga')
    return any(h.get('derrotas') == 0 and h.get('pos') == 1 and h.get('temporada') in primeras for h in _historial(estado))


def _ascendio(estado: dict) -> bool:
    return bool(_momentos(estado, 'ascenso') or _marcas_album(estado, 'ascenso')) or any(
        h.get('ascenso') or _subio_al_cerrar(estado, h) for h in _historial(estado))


def _balon_en_casa(estado: dict) -> bool:
    """Para partidas viejas: la gala ya desbloquea el logro cuando se entrega."""
    mios = {(int(h.get('temporada', 0) or 0), h.get('equipo')) for h in _historial(estado)}
    mios.add((int(estado.get('temporada', 1) or 1), getattr(estado.get('mi_equipo'), 'nombre', None)))
    return any((p.get('temporada'), (p.get('ganador') or {}).get('equipo')) in mios
               for p in _dc(estado).get('balon_oro') or [] if isinstance(p, dict))


def _debuto_canterano(estado: dict) -> bool:
    if _momentos(estado, 'debut'):
        return True
    from alpha_football import album
    return any(f.get('como') == 'cantera' and album.resumen(f)['pj'] > 0 for f in _fichas_album(estado))


def _mejor_canterano(estado: dict) -> int:
    mios = _mis_clubes(estado)
    medias = [int(j.overall) for j in getattr(estado.get('mi_equipo'), 'jugadores', None) or []
              if getattr(j, 'canterano', '') in mios]
    medias += [int(f.get('mmax', 0) or 0) for f in _fichas_album(estado) if f.get('como') == 'cantera']
    return max(medias, default=0)


def _capitan_alpha(estado: dict) -> bool:
    from alpha_football import capitan as K
    mi = estado.get('mi_equipo')
    cap = K.elegido(mi) if mi is not None else None
    partidos = (_dc(estado).get('capitania') or {}).get('partidos') or {}
    return cap is not None and K.rango(cap) == K.ALPHA and int(partidos.get(str(cap.id), 0) or 0) >= 10


def _capitania(estado: dict, clave: str) -> int:
    """Lo más alto de cada capitán en 'partidos' o 'trofeos', o los 'formados'."""
    v = (_dc(estado).get('capitania') or {}).get(clave) or 0
    return int(max(v.values(), default=0) if isinstance(v, dict) else v)


def _nivel_ciudad(estado: dict) -> int:
    from alpha_football import ciudad
    c = ciudad.asegurar(estado)
    return ciudad.nivel_general(c['nivel']) if c else 0


def _nivel_estadio(estado: dict) -> int:
    from alpha_football import ciudad
    c = ciudad.asegurar(estado)
    return c['nivel']['estadio'] if c else 0


def _reputacion(estado: dict) -> int:
    p = _dc(estado).get('patrocinios') or {}
    return int(p.get('reputacion', 0) or 0) if p.get('club') == getattr(estado.get('mi_equipo'), 'nombre', None) else 0


def _escalones(estado: dict) -> list:
    """[(escalón en que lo tomaste, el más alto al que lo llevaste)] de cada club con temporadas cerradas."""
    clubes = [c for c in (_dc(estado).get('crecimiento') or {}).values() if isinstance(c, dict) and c.get('historia')]
    return [(c.get('toma', c['historia'][0]['esc_antes']), max(x['esc'] for x in c['historia'])) for c in clubes]


def _pilar_flojo(estado: dict) -> int:
    """El pilar más bajo de tu club; 0 si ya era grande cuando llegaste (no lo subiste tú) o aún no cierras temporada."""
    from alpha_football import crecimiento
    c = crecimiento.asegurar(estado)
    if not c or not c['historia'] or c.get('toma', c['historia'][0]['esc_antes']) >= 4:
        return 0
    return int(min(c['pilares'].values()))


def _historias_terminadas(estado: dict) -> int:
    return len({t.get('id') for t in (_dc(estado).get('historias') or {}).get('terminadas') or []})


def _max_goles(estado: dict) -> int:
    jugadores = getattr(estado.get('mi_equipo'), 'jugadores', None) or []
    return max((int(getattr(j, 'goles', 0) or 0) for j in jugadores), default=0)


def _caja(estado: dict) -> int:
    return int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0)


def _copas_ganadas(estado: dict) -> set:
    """v0.4.27.0: copas continentales ('champions' / 'libertadores') que ganó el user en su carrera. La copa de la
    temporada se pisa con la siguiente, así que cada revisión anota en datos_carrera['logros']['copas_ganadas'] la
    que vea con tu club de campeón."""
    est = logros(estado)
    ganadas = set(est.get('copas_ganadas') or [])
    user = getattr(estado.get('mi_equipo'), 'nombre', None)
    if user:
        from alpha_football import competiciones as CP
        for tipo in ('champions', 'libertadores'):
            if CP.campeon(estado, tipo) == user:
                ganadas.add(tipo)
    mios = {(int(h.get('temporada', 0) or 0), h.get('equipo')) for h in _historial(estado)}
    for c in _dc(estado).get('campeones_copas') or []:
        ganadas.update(t for t in ('champions', 'libertadores') if (c.get('temporada'), c.get(t)) in mios)
    est['copas_ganadas'] = sorted(ganadas)
    return ganadas


def _gano_intercontinental(estado: dict) -> bool:
    """v0.4.27.0: tu club figura como campeón en el historial de la Intercontinental."""
    user = getattr(estado.get('mi_equipo'), 'nombre', None)
    reg = (estado.get('datos_carrera') or {}).get('intercontinental') or {}
    return bool(user) and any(isinstance(h, dict) and h.get('campeon') == user
                              for h in reg.get('historial') or [])


# logro -> (cuánto llevas, meta); los de meta 1 son de sí o no y no muestran progreso
_MEDIDAS = {
    'bicampeon': (_titulos_de_liga, 2), 'tricampeon': (_titulos_de_liga, 3),
    'rey_continental': (lambda e: len(_copas_ganadas(e)), 2),
    'titulo_dos_clubes': (lambda e: len({c for _t, _cod, c in _palmares(e) if c}), 2),
    'goleador_30': (_max_goles, _GOLES_GOLEADOR), 'millonario': (_caja, _CAJA_MILLONARIO),
    'temporadas_5': (lambda e: len(_historial(e)), 5), 'temporadas_10': (lambda e: len(_historial(e)), 10),
    'canterano_80': (_mejor_canterano, 80), 'capitan_50': (lambda e: _capitania(e, 'partidos'), 50),
    'ciudad_3': (_nivel_ciudad, 3), 'ciudad_5': (_nivel_ciudad, 5), 'estadio_5': (_nivel_estadio, 5),
    'marcas_80': (_reputacion, 80), 'cinco_pilares': (_pilar_flojo, 60), 'historias_12': (_historias_terminadas, 12),
    **{i: (lambda e, k=k: logros(e)['contadores'][k], n) for i, k, n in _UMBRALES},
}
# 'salvado', 'manita', 'clasico_goleada', 'remontada' y 'canteranos_5' solo se ven en el partido
_HECHOS = {
    'titulo_liga': lambda e: _titulos_de_liga(e) >= 1,
    'final_continental': lambda e: any(_es_final(t) for t in _fases(e)),
    'campeon_continental': lambda e: any(_es_campeon(t) for t in _fases(e)),
    'el_alpha': _gano_intercontinental,
    'balon_oro': _balon_en_casa,
    'fichaje_84': _hay_fichaje_de_lujo,
    'ascenso': _ascendio,
    'campeon_segunda': lambda e: bool(_temporadas_con(e, 'liga2')),
    'copa_nacional': lambda e: bool(_temporadas_con(e, 'copa_nacional')),
    'doblete': lambda e: bool(_doblete(e)),
    'triplete': lambda e: bool(_doblete(e) & _temporadas_con(e, 'internacional')),
    'invicto_liga': _liga_invicta,
    'debut_canterano': _debuto_canterano,
    'capitan_trofeo': lambda e: _capitania(e, 'trofeos') >= 1,
    'capitan_formado': lambda e: _capitania(e, 'formados') >= 1,
    'capitan_alpha': lambda e: _capitan_alpha(e),
    'sube_escalon': lambda e: any(b > a for a, b in _escalones(e)),
    'club_grande': lambda e: any(a < 4 <= b for a, b in _escalones(e)),
    'club_gigante': lambda e: any(a <= 2 and b == 5 for a, b in _escalones(e)),
    'historia_1': lambda e: _historias_terminadas(e) >= 1,
    'platino': _todo_lo_demas,
}


def _fases(estado: dict) -> list:
    return [h.get('libertadores') for h in _historial(estado)] + [estado.get('copa_mejor_fase_temp')]


def _cumplido(estado: dict, logro_id: str) -> bool:
    if logro_id in _HECHOS:
        return _HECHOS[logro_id](estado)
    if logro_id in _MEDIDAS:
        medir, meta = _MEDIDAS[logro_id]
        return medir(estado) >= meta
    return False


def revisar(estado: dict, temporada: Optional[int] = None, jornada: Optional[int] = None) -> list:
    """Los logros que salen de mirar el estado guardado. Se llama al cerrar cada jornada y al cerrar la temporada;
    devuelve los ids recién desbloqueados. La primera pasada de una partida reconoce lo ya cumplido y, si son
    varios, los cuenta en una sola noticia."""
    nuevos: list = []
    if _fuera_de_carrera(estado):
        return nuevos
    est = logros(estado)
    primera = est.get('revision') != _REVISION
    sin_platino = 'platino' not in est['obtenidos']
    for logro_id, _titulo, _desc in LOGROS:
        try:
            if (logro_id not in est['obtenidos'] and _cumplido(estado, logro_id)
                    and desbloquear(estado, logro_id, temporada, jornada, avisar=not primera)):
                nuevos.append(logro_id)
        except Exception as e:
            logger.error(f"logros: no se pudo revisar {logro_id}: {e}", exc_info=True)
    if sin_platino and 'platino' in est['obtenidos'] and 'platino' not in nuevos:     # cayó solo con el último
        nuevos.append('platino')
    if primera and estado.get('mi_equipo') is not None:
        est['revision'] = _REVISION
        if len(nuevos) == 1:
            del est['obtenidos'][nuevos[0]]
            desbloquear(estado, nuevos[0], temporada, jornada)
        elif nuevos:
            _publicar_resumen(estado, nuevos, temporada, jornada)
    return nuevos


def _progreso(estado: dict, logro_id: str, obtenido: bool) -> Optional[tuple]:
    medir, meta = _MEDIDAS.get(logro_id, (None, 1))
    if meta <= 1:
        return None
    if obtenido:
        return meta, meta
    try:
        return max(0, min(meta, int(medir(estado)))), meta
    except Exception as e:
        logger.error(f"logros: no se pudo medir {logro_id}: {e}", exc_info=True)
        return 0, meta


def para_overlay(estado: dict) -> list:
    """[{'id','titulo','descripcion','categoria','progreso','obtenido','temporada','jornada'}]: los obtenidos primero
    (el más reciente arriba) y después los pendientes en el orden de LOGROS. `progreso` es (hecho, meta) o None."""
    obtenidos = logros(estado)['obtenidos']
    orden = {i: n for n, i in enumerate(obtenidos)}
    filas = []
    for logro_id, titulo, descripcion in LOGROS:
        ob = obtenidos.get(logro_id) if isinstance(obtenidos.get(logro_id), dict) else None
        filas.append({'id': logro_id, 'titulo': titulo, 'descripcion': _con_copas(descripcion), 'obtenido': ob is not None,
                      'categoria': CATEGORIA[logro_id], 'progreso': _progreso(estado, logro_id, ob is not None),
                      'temporada': int((ob or {}).get('temporada', 0) or 0),
                      'jornada': int((ob or {}).get('jornada', 0) or 0)})
    hechos = sorted((f for f in filas if f['obtenido']),
                    key=lambda f: (-f['temporada'], -f['jornada'], -orden.get(f['id'], 0)))
    return hechos + [f for f in filas if not f['obtenido']]
