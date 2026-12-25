# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS TARJETAS DE LAS SECCIONES DEL HUB
Dirección, Oficina, Negociaciones y Finanzas: cada tarjeta enseña el dato que importa sin abrirla.

Un dato es (cifra, qué es, filas, alerta): `filas` son pares (texto, valor a la derecha) y con `alerta` la cifra va
en rojo (algo va mal). Se calculan como mucho una vez por segundo y ninguno cambia la partida de forma visible.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football.ui import finanzas_comun as FC, manga as M

logger = logging.getLogger(__name__)

VIGENCIA_MS = 1000


def _m(v) -> str:
    v = int(v or 0)
    signo, v = "-" if v < 0 else "", abs(v)
    if v >= 1_000_000:
        return f"{signo}${v / 1_000_000:.1f}M"
    return f"{signo}${v / 1000:.0f}K" if v else "$0"


def _dc(estado: dict) -> dict:
    return estado.get('datos_carrera') or {}


def _nombre(j) -> str:
    return f"{getattr(j, 'nombre', '')} {getattr(j, 'apellido', '')}".strip()


def _plural(n: int, uno: str, varios: str) -> str:
    return uno if n == 1 else varios


def _bajas(j) -> str:
    from alpha_football.energia import texto_lesion
    from alpha_football.sanciones import sancionado_en_algo
    if getattr(j, 'lesion_dias', 0) > 0:
        return texto_lesion(j.lesion_dias, corto=True)
    return "sancionado" if sancionado_en_algo(j) else ''


# ════════════════════════════════════════════════════════════ Dirección
def _formacion(estado, mi):
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    once = [mi.jugadores[i] for i in (getattr(alin, 'titulares', None) or []) if 0 <= i < len(mi.jugadores)]
    fuera = [(j, t) for j, t in ((j, _bajas(j)) for j in once) if t]
    from alpha_football.estilos import NOMBRE_ESTILO, normalizar_estilo
    media = sum(j.overall for j in once) // len(once) if once else 0
    filas = [("Media del once", str(media)),
             ("Estilo", NOMBRE_ESTILO.get(normalizar_estilo(mi.estilo_dt), mi.estilo_dt)),
             ("Bajas en el once", str(len(fuera)))]
    filas += [(_nombre(j), t) for j, t in fuera]
    return (str(getattr(alin, 'formacion', '—')),
            f"{len(fuera)} {_plural(len(fuera), 'baja', 'bajas')} en el once" if fuera else "once completo",
            filas, bool(fuera))


def _plantilla(estado, mi):
    js = mi.jugadores
    fuera = [j for j in js if _bajas(j)]
    venta = sum(1 for j in js if getattr(j, 'transferible', False))
    filas = [("Media", str(mi.ovr_promedio)), ("Lesionados o sancionados", str(len(fuera))),
             ("Transferibles", str(venta))]
    filas += [(_nombre(j), str(j.overall)) for j in sorted(js, key=lambda j: -j.overall)[:3]]
    return str(len(js)), "jugadores", filas, False


def _cantera(estado, mi):
    chicos = _dc(estado).get('cantera')
    if not isinstance(chicos, list):
        return "?", "sin informe todavía", [("Pasa a conocer a los pelados", "")], False
    from alpha_football import cantera as K, cantera_vida as VIDA
    esperan = VIDA.sucesos(estado)
    mejores = sorted(((*VIDA.rango(estado, j), j) for j in K.cantera(estado)), key=lambda x: (-x[0] - x[1], x[2].id))
    filas = [(j.nombre_completo, f"potencial {a} a {b}" if a != b else f"potencial {b}") for a, b, j in mejores]
    if esperan:
        filas.insert(0, ("Decisiones por tomar", str(len(esperan))))
    return str(len(chicos)), _plural(len(chicos), "canterano", "canteranos"), filas, False


def _ciudad(estado, mi):
    from alpha_football import ciudad
    ciudad.asegurar(estado)
    niveles = [ciudad.nivel(estado, k) for k in ciudad.ORDEN]
    filas = []
    for k in ciudad.ORDEN:
        o = ciudad.obra_de(estado, k)
        if o:
            filas.append((f"Obra: {ciudad.INSTALACIONES[k]['nombre']}", f"{ciudad.dias_restantes(o)} días"))
    p = ciudad.pedido(estado)
    if p:
        filas.append(("La directiva pide", ciudad.INSTALACIONES[p['k']]['nombre']))
    filas += [(ciudad.INSTALACIONES[k]['nombre'], f"nivel {ciudad.nivel(estado, k)}") for k in ciudad.ORDEN]
    return f"{sum(niveles) / len(niveles):.1f}", "nivel medio de 5", filas, False


def _calendario(estado, mi):
    from alpha_football import calendario as CAL
    evs = CAL.eventos_user(estado)
    faltan = [e for e in evs if not e['jugado']]
    filas = [(f"{e['etiqueta'] if e['tipo'] == 'liga' else 'Copa'} · vs {e['rival']}",
              "en casa" if e['local'] else "fuera") for e in faltan[:12]]
    if not faltan:
        return "Fin", "no quedan partidos", filas, False
    return CAL.texto_fecha(faltan[0]['fecha'], False), "próximo partido", filas, False


# ════════════════════════════════════════════════════════════ Negociaciones
def _buscador(estado, mi):
    from alpha_football import temporada as T
    dias = T.dias_para_cierre(estado)
    filas = [("Tu presupuesto", _m(mi.balance)), ("Plantilla", f"{len(mi.jugadores)} jugadores")]
    if dias is None:
        return "Cerrado", "el mercado", filas, False
    if dias <= 0:
        return "Hoy", "cierra el mercado", filas, True
    return str(dias), _plural(dias, "día para el cierre", "días para el cierre"), filas, dias <= 3


def _favoritos(estado, mi):
    favs = list(_dc(estado).get('favoritos') or [])
    return (str(len(favs)), _plural(len(favs), "jugador en la mira", "jugadores en la mira"),
            [(n, "") for n in favs] or [("Todavía no le echas el ojo a nadie", "")], False)


def _ofertas(estado, mi):
    ofertas = list(estado.get('ofertas_recibidas') or [])
    filas = []
    for of in ofertas:
        j, comprador = of.get('jugador'), of.get('comprador') or of.get('club')
        filas.append((f"{_nombre(j)} → {getattr(comprador, 'nombre', comprador) or '?'}",
                      _m(of.get('monto')) if of.get('monto') else "préstamo"))
    return (str(len(ofertas)), "sin responder",
            filas or [("Nadie pregunta por los tuyos. Ofende.", "")], bool(ofertas))


def _historial(estado, mi):
    pases = list(_dc(estado).get('historial_pases') or [])
    propios = [p for p in pases if p.get('propio')]
    filas = [(f"{p.get('jugador', '?')} → {p.get('a', '?')}", _m(p.get('monto')))
             for p in reversed((propios or pases)[-12:])]
    return (str(len(propios)), _plural(len(propios), "pase tuyo", "pases tuyos"),
            filas or [("Aún no se mueve nadie", "")], False)


def _ojeador(estado, mi):
    recs = list((_dc(estado).get('ojeador') or {}).get('recs') or [])
    if not recs:
        return "3", "recomendados por ventana", [("Entra a ver a quién encontró", "")], False
    return (str(len(recs)), _plural(len(recs), "recomendado", "recomendados"),
            [(r.get('jugador', '?'), r.get('posicion', '')) for r in recs], False)


def caja_mercado(screen, rect: pygame.Rect, estado: dict) -> None:
    """El hueco que sobra en la portada de Negociaciones: con qué cuentas. No se pulsa."""
    from alpha_football.market import PLANTILLA_MAXIMA
    from alpha_football.ui import mercado_comun as MC
    mi = estado.get('mi_equipo')
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, M.TINTA, r)
    M.insignia(screen, mi, (r.right - 46, r.y + 46), 56)
    M.texto(screen, "Para gastar", (r.x + 18, r.y + 24), 18, 'negrita', M.GRIS_CLARO, 'midleft')
    M.texto(screen, _m(mi.balance), (r.x + 18, r.y + 68), 62, 'titulo', M.PAPEL, 'midleft', r.width - 110)
    plazas = len(mi.jugadores)
    for i, (rotulo, valor) in enumerate((("Plantilla", f"{plazas} de {PLANTILLA_MAXIMA}"),
                                         ("Mercado", MC.mercado(estado)[1]))):
        y = r.y + 124 + i * 34
        M.texto(screen, rotulo, (r.x + 18, y), 17, 'texto', M.GRIS_CLARO, 'midleft')
        M.texto(screen, valor, (r.right - 18, y), 20, 'negrita', M.PAPEL, 'midright', r.width - 130)
    M.barra(screen, (r.x + 18, r.y + 186, r.width - 36, 10), plazas, PLANTILLA_MAXIMA, M.PAPEL, M.GRIS)
    M.texto(screen, "Gasta con cariño: la directiva cuenta las monedas.", (r.x + 18, r.bottom - 20), 15, 'texto',
            M.GRIS_CLARO, 'midleft', r.width - 36)


# ════════════════════════════════════════════════════════════ Oficina
def _notificaciones(estado, mi):
    from alpha_football.correo import bandeja, no_leidos
    n = no_leidos(estado)
    return (str(n), "sin leer", [(m.get('asunto', ''), "") for m in bandeja(estado)[:8]]
            or [("Bandeja vacía. Qué paz.", "")], bool(n))


def _noticias(estado, mi):
    from alpha_football import noticias as N
    vivas = N.activas(estado)
    n = sum(1 for x in vivas if not x.get('leida'))
    return (str(n), "sin leer", [(N.sin_marcas(x.get('titular', '')), "") for x in vivas[:8]]
            or [("Hoy nadie ha metido la pata", "")], False)


def _estadisticas(estado, mi):
    liga = estado.get('liga')
    tabla = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
    puesto = next((i + 1 for i, e in enumerate(tabla) if e.id == mi.id), len(tabla))
    filas = [("Puntos", str(mi.puntos)), ("Goles a favor y en contra", f"{mi.gf}-{mi.gc}")]
    goleador = max(mi.jugadores, key=lambda j: j.goles, default=None)
    if goleador is not None and goleador.goles:
        filas.append(("Goleador: " + _nombre(goleador), str(goleador.goles)))
    pasador = max(mi.jugadores, key=lambda j: j.asistencias, default=None)
    if pasador is not None and pasador.asistencias:
        filas.append(("Asistente: " + _nombre(pasador), str(pasador.asistencias)))
    return f"{puesto}º", "en la tabla", filas, puesto > len(tabla) - 2 and any(e.puntos for e in tabla)


def _copa(estado, mi):
    from alpha_football.ui.copa_screen import linea_copa_user
    linea = linea_copa_user(estado)
    if not linea:
        return "Fuera", "no la juegas este año", [("Se ve por televisión", "")], False
    texto = linea.split(': ', 1)[-1] if linea.startswith("Copa: ") else linea.replace("Copa · ", "", 1)
    partes = [p for p in texto.split(' · ') if p]
    return "Dentro" if linea.startswith("Copa · ") else "Copa", partes[0], [(p, "") for p in partes[1:]], False


def _copa_nacional(estado, mi):
    from alpha_football import copas_nacionales as NAC
    c = NAC.copa_user(estado)
    if not c:
        return "Aún no", "el sorteo está por salir", [("Bolillas en la urna", "")], False
    fuera = NAC.eliminado(estado)
    valor = "Campeón" if c.get('campeon') == mi.nombre else "Fuera" if fuera else "Dentro"
    return valor, NAC.nombre(c['pais']), [(NAC.linea_user(estado), "")], False


def _carrera(estado, mi):
    from alpha_football.ui.career_screen import _resumen_historial
    tot = _resumen_historial(list(estado.get('historial') or []))
    from alpha_football import copas_nacionales as NAC
    filas = [("Ligas ganadas", str(tot['ligas'])), ("Copas internacionales", str(tot['copas'])),
             ("Copas nacionales", str(len(NAC.titulos(estado)))),
             ("Temporadas cerradas", str(tot['temporadas'])),
             ("Mejor campaña", f"{tot['mejor_pts']} pts" if tot['mejor_pts'] else "por escribir")]
    return str(estado.get('temporada', 1)), "temporada en curso", filas, False


def _album(estado, mi):
    from alpha_football import album as A
    lista = A.jugadores(estado)
    goleadores = sorted((x for x in lista if x[2]['g']), key=lambda x: -x[2]['g'])
    return (str(len(lista)), _plural(len(lista), "jugador tuyo", "jugadores tuyos"),
            [(f['n'], f"{r['g']} goles") for _k, f, r in goleadores[:8]]
            or [("Las estampas están por pegar", "")], False)


def _momentos(estado, mi):
    from alpha_football import momentos as MO
    from alpha_football.ui.momentos_screen import frase
    lista = MO.lista(estado)
    return (str(len(lista)), _plural(len(lista), "momento guardado", "momentos guardados"),
            [(frase(m), f"Temp. {m.get('temporada_de', m['temporada'])}") for m in lista[:8]] or [("El primero está por llegar", "")], False)


def _historias(estado, mi):
    from alpha_football import historias as HI
    lista = HI.libro(estado)
    vividas = [x for x in lista if x['estado'] != 'oculta']
    filas = [(x['historia']['titulo'], "en curso" if x['estado'] == 'curso' else "terminada") for x in vividas]
    return f"{len(vividas)} de {len(lista)}", "historias vividas", filas or [("La primera llega jugando", "")], HI.por_mostrar(estado)


def _otras_ligas(estado, mi):
    from alpha_football.paises import pais_de
    liga_mia = getattr(estado.get('liga'), 'tipo', '')
    filas, n = [], 0
    for tipo, liga in (estado.get('primera_division') or {}).items():
        equipos = getattr(liga, 'equipos', None)
        if not equipos:
            continue
        n += 1
        if tipo != liga_mia:
            lider = max(equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf))
            filas.append((f"{(pais_de(tipo) or {}).get('corto', tipo)} · {lider.nombre}", f"{lider.puntos} pts"))
    n += sum(1 for l in (estado.get('segunda_division') or {}).values() if getattr(l, 'equipos', None))
    return str(n), "ligas en vivo", filas, False


def _objetivos(estado, mi):
    from alpha_football.directiva import confianza, texto_confianza
    c = confianza(estado)
    filas = []
    for clave, rotulo in (('objetivo', "Liga"), ('objetivo_copa', "Copa")):
        texto = (_dc(estado).get(clave) or {}).get('texto')
        if texto:
            filas.append((f"{rotulo}: {texto}", ""))
    return str(c), f"confianza {texto_confianza(c).lower()}", filas, c < 25


def _contrato(estado, mi):
    from alpha_football import carrera_dt as CD
    c = CD.contrato(estado)
    if not c:
        return "—", "sin contrato", [], False
    quedan = int(c.get('hasta', 0)) - int(estado.get('temporada', 1) or 1) + 1
    filas = [("Vence al final de la temporada", str(c.get('hasta', '?'))),
             ("Temporadas que quedan", str(max(0, quedan))), ("Patrimonio", _m(CD.patrimonio(estado)))]
    return _m(c.get('sueldo')), "de sueldo al año", filas, False


def _ofertas_dt(estado, mi):
    from alpha_football.ui.ofertas_dt_screen import filas as ofertas
    lista = ofertas(estado)
    n = len(lista)
    return (str(n), _plural(n, "club te quiere", "clubes te quieren"),
            [(getattr(o.get('club'), 'nombre', o.get('club')), "") for o in lista]
            or [("El teléfono no suena", "")], bool(n))


# ════════════════════════════════════════════════════════════ Finanzas
def _resumen(estado, mi):
    from alpha_football import finanzas as F
    c = FC.cuentas(estado)
    libro = _dc(estado).get('finanzas') or {}
    gastos = sum(int(libro.get(k, 0) or 0) for k in F.GASTOS_LIBRO)
    entradas = sum(int(libro.get(k, 0) or 0) for k in F.CLAVES_LIBRO if k not in F.GASTOS_LIBRO)
    filas = [("Sueldos al año", FC.dinero(c['masa']))]
    if c['tope']:
        filas.append(("Tope de la directiva", FC.dinero(c['tope'])))
    filas += [("Entró esta temporada", FC.dinero(entradas)), ("Salió esta temporada", FC.dinero(gastos)),
              ("Lo que vale el club", FC.dinero(F.valor_club(mi, estado)))]
    movs = F.transacciones(estado)[:8]
    filas += [(str(t.get('concepto', '')), FC.dinero(t.get('importe', t.get('monto')))) for t in movs]
    return (FC.dinero(mi.balance), "en caja", filas,
            mi.balance < 0 or bool(c['tope'] and c['masa'] > c['tope']))


def resumen_finanzas(screen, rect: pygame.Rect, estado: dict) -> None:
    """La portada de Finanzas: ¿voy bien?, ¿me echan?, ¿cuánto puedo gastar? y qué hacer ahora."""
    try:
        c = FC.cuentas(estado)
        nivel, titular, porque = FC.veredicto(estado, c)
        que = FC.alertas(estado, c)[0][0]
    except Exception as e:
        logger.error(f"No se pudo resumir la plata del club: {e}")
        return
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, M.TINTA, r)
    x, ancho = r.x + 22, 720
    M.texto(screen, titular, (x, r.y + 30), 40, 'titulo', M.PAPEL if nivel == 'bien' else M.ROJO_CLARO, 'midleft',
            ancho, 26)
    M.texto(screen, porque, (x, r.y + 66), 19, 'negrita', M.PAPEL, 'midleft', ancho, 14)
    M.texto(screen, f"Ahora: {que}", (x, r.y + 100), 18, 'texto', M.GRIS_CLARO, 'midleft', ancho, 14)
    for i, (rotulo, v, malo) in enumerate((("Puedes gastar hoy", FC.dinero(c['gastable']), not c['gastable']),
                                           ("En caja", FC.dinero(c['saldo']), c['saldo'] < 0),
                                           ("Al cierre", FC.dinero(c['proyeccion']), c['proyeccion'] < c['minimo']))):
        caja = pygame.Rect(r.x + 764 + i * 156, r.y + 14, 148, r.height - 28)
        pygame.draw.rect(screen, M.PAPEL, caja)
        M.texto(screen, rotulo, (caja.centerx, caja.y + 22), 16, 'negrita', ancla='center', ancho=caja.width - 10)
        M.texto(screen, v, (caja.centerx, caja.y + 62), 44, 'titulo', M.ROJO if malo else M.TINTA, 'center',
                caja.width - 12, 24)


def _contratos(estado, mi):
    def quedan(j):
        return int(getattr(j, 'contrato_anios', 2) or 2)
    orden = sorted(mi.jugadores, key=lambda j: (quedan(j), -j.overall))
    n = sum(1 for j in orden if quedan(j) <= 1)
    return (str(n), _plural(n, "contrato por vencer", "contratos por vencer"),
            [(f"{quedan(j)} {_plural(quedan(j), 'año', 'años')} · {_nombre(j)} ({j.overall})", FC.dinero(j.salario))
             for j in orden[:14]], bool(n))


def _patrocinios(estado, mi):
    from alpha_football import patrocinios as P
    contratos = P.datos(estado)['contratos']
    filas = [(f"{esp.title()}: {c['marca']}" if c else f"{esp.title()}: libre", FC.dinero(c['fijo']) if c else "")
             for esp, c in contratos.items()]
    ofertas = len(P.datos(estado)['ofertas'])
    filas.append(("Ofertas en la mesa", str(ofertas)))
    for c in contratos.values():
        if c:
            anios = int(c.get('anios', 0) or 0)
            filas.append((f"{c['marca']}: quedan {anios} {_plural(anios, 'año', 'años')}", ""))
            filas.append((f"Bono por objetivo de {c['marca']}", FC.dinero(c.get('bono'))))
    return FC.dinero(P.ingreso_anual(estado)), "al año en marcas", filas, False


def _entrenamiento(estado, mi):
    from alpha_football import entrenamiento as E
    d, clave, cursos = E.datos(estado), E.semana_actual(estado), E.especiales(estado)
    aviso = E.aviso_sobrecarga(estado)
    filas = [("Días fuertes por semana", str(d['semana'].count('fuerte'))), ("Cursos especiales", f"{len(cursos)} de {E.MAX_ESPECIALES}")]
    filas += [(f"{_nombre(c['jugador'])}: {c['texto']}", f"{c['avance'] * 100:.0f} %") for c in cursos]
    return (E.SEMANAS[clave][0] if clave else "A tu gusto"), ("semana con sobrecarga" if aviso else "semana de trabajo"), filas, bool(aviso)


def _tecnico(estado, mi):
    from alpha_football import tecnico as T
    f, editado = T.ficha(estado), T.guardado(estado) is not None
    filas = [("Edad", f"{f['edad']} años"), ("Peinado", T.nombre_opcion('pelo', f['pelo'])), ("Barba", T.nombre_opcion('barba', f['barba']))]
    return ("A tu gusto" if editado else "Sin editar"), str(estado.get('dt_nombre') or "tu técnico"), filas, False


DATOS = {
    'entrenamiento': _entrenamiento,
    'team_screen': _formacion, 'plantilla_screen': _plantilla, 'cantera_screen': _cantera,
    'calendario_screen': _calendario, 'ciudad_screen': _ciudad,
    'buscador_screen': _buscador, 'favoritos_screen': _favoritos, 'ofertas_screen': _ofertas,
    'historial_pases_screen': _historial, 'ojeador_screen': _ojeador,
    'notificaciones_screen': _notificaciones, 'noticias_screen': _noticias, 'stats_screen': _estadisticas,
    'copa_screen': _copa, 'copa_nacional_screen': _copa_nacional, 'career_screen': _carrera, 'album_screen': _album, 'momentos_screen': _momentos, 'libro_screen': _historias, 'otras_ligas_screen': _otras_ligas,
    'objetivos_screen': _objetivos, 'contrato_dt_screen': _contrato, 'ofertas_dt_screen': _ofertas_dt,
    'tecnico_screen': _tecnico,
    'finanzas_screen': _resumen, 'contratos': _contratos, 'patrocinios_screen': _patrocinios,
}


def datos(estado: dict, destinos: list) -> dict:
    """{destino: dato} de las tarjetas a la vista; se recalcula como mucho una vez por segundo."""
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    clave = (id(liga), id(mi), estado.get('temporada'), getattr(liga, 'jornada_actual', 0), tuple(destinos))
    cache, ahora = estado.get('_hub_datos'), pygame.time.get_ticks()
    if cache and cache[0] == clave and ahora - cache[1] < VIGENCIA_MS:
        return cache[2]
    r = {}
    for destino in destinos:
        funcion = DATOS.get(destino)
        if funcion is None:
            continue
        try:
            r[destino] = funcion(estado, mi)
        except Exception as e:
            logger.error(f"No se pudo leer el dato de la tarjeta {destino}: {e}")
    estado['_hub_datos'] = (clave, ahora, r)
    return r


# ════════════════════════════════════════════════════════════ dibujo
def dibujar(screen, rect: pygame.Rect, titulo: str, sub: str, dato: Optional[tuple], fuerte: bool,
            pendientes: int = 0) -> None:
    """Una tarjeta: título, la cifra que importa, sus filas y, si hay sitio, para qué sirve."""
    r = pygame.Rect(rect)
    M.vineta(screen, r, M.PAPEL, borde=6 if fuerte else M.BORDE)
    cab = pygame.Rect(r.x, r.y, r.width, 40)
    pygame.draw.rect(screen, M.TINTA if fuerte else M.TONO, cab)
    pygame.draw.line(screen, M.TINTA, (r.x, cab.bottom), (r.right - 1, cab.bottom), M.BORDE)
    M.texto(screen, titulo, (r.x + 14, cab.centery + 2), 30, 'titulo', M.PAPEL if fuerte else M.TINTA, 'midleft',
            r.width - 64, 20)
    if pendientes:
        M.punto(screen, (r.right - 24, cab.centery), pendientes)
    alta = r.height >= 220
    y = r.y + 72
    if dato is None:
        M.parrafo(screen, sub, (r.x + 14, r.y + 56, r.width - 28, r.height - 68), 18, color=M.GRIS)
        return
    cifra, que, filas, alerta = dato
    d = M.texto(screen, cifra, (r.x + 14, y), 48 if alta else 40, 'titulo', M.ROJO if alerta else M.TINTA, 'midleft',
                r.width // 2, 24)
    M.texto(screen, que, (d.right + 12, y + 2), 18, 'negrita', ancla='midleft', ancho=r.right - d.right - 26, minimo=14)
    fondo = r.bottom - (36 if alta else 4)
    y = r.y + 100
    for texto, valor in filas[:max(0, (fondo - y) // 24)]:
        pygame.draw.line(screen, M.PISTA, (r.x + 14, y), (r.right - 14, y))
        w = M.texto(screen, valor, (r.right - 14, y + 13), 16, 'negrita', ancla='midright', ancho=r.width // 3,
                    minimo=14).width if valor else 0
        M.texto(screen, texto, (r.x + 14, y + 13), 16, ancla='midleft', ancho=r.width - w - 40, minimo=14)
        y += 24
    if alta:
        M.texto(screen, sub, (r.x + 14, r.bottom - 18), 15, color=M.GRIS, ancla='midleft', ancho=r.width - 28,
                minimo=14)
