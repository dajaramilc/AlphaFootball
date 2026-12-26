# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL RIVAL EN VIVO
La ventana de la tecla R: su cancha con las caras de los que juegan, por dónde ataca, por dónde está flojo, su figura,
el DT, los cambios y el banco. No decide nada: lee lo que ya se vio del partido.

- leer(estado, eq, lado): todo lo que se cuenta, como dict (sin dibujar).
- dibujar(screen, estado, eq, lado, reparto, panel, volver, mouse_pos)
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import pygame

from alpha_football import formaciones as F
from alpha_football import reloj_partido as RJ
from alpha_football.partido_ctx import clave, nota_en_vivo
from alpha_football.ui import manga as M
from alpha_football.ui import vinetas as V

logger = logging.getLogger(__name__)

CARRILES = ('izquierda', 'centro', 'derecha')           # vistos desde el rival, que ataca hacia arriba
MENTALIDADES = ('autobus', 'defensiva', 'normal', 'ofensiva', 'todo_o_nada')
CORTAS = ("Autobús", "Defensiva", "Normal", "Ofensiva", "Todo o nada")
CANSADO, FUNDIDO = 70, 55                               # los mismos cortes de energia.py
_DEFIENDEN = ('LI', 'LD', 'CAI', 'CAD', 'DFC', 'MCD', 'MI', 'MD')


# ════════════════════════════════════════════════════════════ lectura
def carril(puesto: str) -> int:
    return 0 if puesto in ('LI', 'CAI', 'MI', 'EI') else 2 if puesto in ('LD', 'CAD', 'MD', 'ED') else 1


def _formacion(eq, puestos: list) -> str:
    """La formación que mejor calza con los puestos de ahora (la suya, si empatan)."""
    suya = getattr(getattr(eq, 'alineacion_activa', None), 'formacion', None) or F.FORMACION_DEFECTO

    def calza(f):
        libres = list(F.puestos_detalle(f))
        n = 0
        for p in puestos:
            if p in libres:
                libres.remove(p)
                n += 1
        return n
    return max([suya] + [f for f in F.lista_formaciones() if f != suya], key=calza)


def _en_puestos(formacion: str, cancha: list, ctx) -> list:
    """[(puesto, x, y, jugador o None)]: los 11 lugares; el de un expulsado o lesionado sin cambio queda vacío."""
    lugares = [[p, x, y, None] for p, (x, y) in zip(F.puestos_detalle(formacion), F.posiciones(formacion))]
    faltan = []
    for j in cancha:
        q = next((z for z in lugares if z[3] is None and z[0] == ctx.puestos.get(clave(j))), None)
        if q is None:
            faltan.append(j)
        else:
            q[3] = j
    linea = {'POR': .92, 'DEF': .72, 'MED': .48, 'DEL': .2}
    for j in faltan:
        libres = [z for z in lugares if z[3] is None]
        if libres:
            min(libres, key=lambda z: abs(z[2] - linea.get(getattr(j, 'posicion', 'MED'), .5)))[3] = j
    return [tuple(z) for z in lugares]


def _energia(ctx, j, minuto: int, estilo: str) -> float:
    from alpha_football.energia import energia_en_minuto
    from alpha_football.estilos import factor_gasto_estilo
    k = clave(j)
    e = energia_en_minuto(j, max(0, ctx.transcurrido(minuto) - ctx.transcurrido(ctx.entrada.get(k, 0))), factor_gasto_estilo(estilo)) + ctx.energia.get(k, 0)
    return max(0.0, min(100.0, e))


def _porque(d: Optional[dict], hueco: str) -> str:
    """La razón, en una frase, de que por ahí esté flojo."""
    if hueco:
        return hueco
    if d is None:
        return "ahí no tiene a nadie."
    n = d['nombre']
    if d['energia'] < FUNDIDO:
        return f"{n} ya no tiene piernas."
    if d['amarilla']:
        return f"{n} tiene amarilla y va a medir cada entrada."
    if d['nota'] < 5.8:
        return f"{n} está teniendo una tarde para olvidar."
    if d['energia'] < CANSADO:
        return f"{n} empieza a resoplar."
    return f"{n} es lo más blandito que tienen atrás."


_ultima: dict = {}


def leer(estado: dict, eq: Any, lado: str) -> dict:
    ctx, evs = estado.get('sim_ctx'), estado.get('sim_eventos_procesados') or []
    minuto = int(estado.get('sim_minuto', 0) or 0)
    marca = (id(ctx), lado, minuto, len(evs), tuple(clave(j) for j in ctx.en_cancha.get(lado, [])))
    if _ultima.get('marca') == marca:
        return _ultima['datos']
    estilo = ctx.estilos.get(lado) or getattr(eq, 'estilo_dt', '') or 'anchelottismo'
    cancha = list(ctx.en_cancha.get(lado, []))
    formacion = _formacion(eq, [ctx.puestos.get(clave(j)) for j in cancha])

    def ficha(j) -> dict:
        k = clave(j)
        return {'j': j, 'k': k, 'nombre': getattr(j, 'apellido', '') or getattr(j, 'nombre_completo', '?'), 'nota': nota_en_vivo(ctx, k),
                'energia': _energia(ctx, j, minuto, estilo), 'goles': ctx.goles.get(k, 0), 'asist': ctx.asist.get(k, 0),
                'amarilla': bool(ctx.amarillas.get(k)), 'entro': int(ctx.entrada.get(k, 0)), 'media': getattr(j, 'overall', 0)}
    lugares = [(p, x, y, ficha(j) if j is not None else None) for p, x, y, j in _en_puestos(formacion, cancha, ctx)]

    # se fueron sin que entrara nadie por ellos: expulsados y lesionados sin cambio
    bajas = []
    for i in ctx.incidencias:
        k = i['jugador_id']
        if ctx.lado_jugador.get(k) == lado and i.get('tipo') in ('sancion', 'lesion') and k in ctx.jugadores:
            bajas.append({'j': ctx.jugadores[k], 'k': k, 'roja': i['tipo'] == 'sancion', 'minuto': int(ctx.salida.get(k, minuto)),
                          'nombre': getattr(ctx.jugadores[k], 'apellido', '?'), 'puesto': ctx.puestos.get(k)})
    huecos = {}
    pendientes = list(bajas)
    for p, x, y, d in lugares:
        if d is None:
            b = next((b for b in pendientes if b['puesto'] == p), pendientes[0] if pendientes else None)
            if b is not None:
                pendientes.remove(b)
                huecos[(x, y)] = b

    # por dónde ataca: la calidad de los de arriba en cada carril y, sobre todo, por dónde ha rematado
    peso = [0.0, 0.0, 0.0]
    for p, x, y, d in lugares:
        if d is not None and p not in ('POR', 'DFC', 'MCD'):
            arriba = 1.0 if p in ('EI', 'ED', 'DC', 'SD', 'MCO') else .6 if p in ('MI', 'MD') else .3
            peso[carril(p)] += arriba * max(1, d['media'] - 45) / 40 / (2.2 if carril(p) == 1 else 1)
    for e in evs:
        if e.get('tipo') in ('gol', 'tiro', 'ocasion') and e.get('lado') == lado and not e.get('en_contra'):
            for j, v in ((e.get('jugador'), .7), (e.get('asistente'), .5)):
                if j is not None and ctx.lado_jugador.get(clave(j)) == lado:
                    peso[carril(ctx.puestos.get(clave(j), ''))] += v
    total = sum(peso) or 1
    parte = [round(100 * x / total) for x in peso]

    # el lado flojo: el carril con la defensa más débil, cansada, amonestada o incompleta
    fuerza, peor = [], []
    for c in range(3):
        suyos = [d for p, _x, _y, d in lugares if p in _DEFIENDEN and carril(p) == c]
        valores = [(0 if d is None else d['media'] * (.7 + .3 * min(1, d['energia'] / CANSADO)) + (d['nota'] - 6) * 4 - 5 * d['amarilla'], i)
                   for i, d in enumerate(suyos)]
        fuerza.append(sum(v for v, _ in valores) / len(valores) if valores else 30)
        peor.append(suyos[min(valores)[1]] if valores else None)
    flojo = min(range(3), key=lambda c: fuerza[c])
    hueco = next((f"se quedó sin {b['nombre']} y no lo ha tapado." for (x, y), b in huecos.items()
                  if carril(b['puesto'] or '') == flojo and b['puesto'] in _DEFIENDEN), '')

    cambios = []
    for e in evs:
        if e.get('tipo') == 'cambio' and (e.get('lado') or ctx.lado_de_equipo(e.get('equipo_id'))) == lado and e.get('entra') is not None:
            sale = e.get('sale') or e.get('sale_obj')
            cambios.append((int(e['minuto']), e['entra'], sale))
    from alpha_football.engine import suplentes_disponibles
    banco = sorted(suplentes_disponibles(ctx, lado, eq), key=lambda j: -getattr(j, 'overall', 0))
    todos = [d for *_, d in lugares if d is not None]
    figura = max(todos, key=lambda d: (d['nota'], d['goles'], d['media'])) if todos else None
    dt = (ctx.ambiente.dt.get(lado) if ctx.ambiente is not None else None) or None
    if not dt:
        from alpha_football.entrenadores import dt_de
        try:
            d = dt_de(estado, eq) or {}
        except Exception as e:
            logger.error(f"No se pudo leer el DT rival: {e}")
            d = {}
        dt = (d.get('nombre', ''), None)
    remates = {}
    for e in evs:
        if e.get('tipo') in ('gol', 'tiro', 'ocasion') and e.get('jugador') is not None:
            remates[clave(e['jugador'])] = remates.get(clave(e['jugador']), 0) + 1
    datos = {'formacion': formacion, 'estilo': estilo, 'lugares': lugares, 'huecos': huecos, 'bajas': bajas, 'parte': parte,
             'ataca': max(range(3), key=lambda c: parte[c]), 'flojo': flojo, 'porque': _porque(peor[flojo], hueco), 'cambios': cambios,
             'tope': ctx.tope_cambios, 'hechos': max(len(cambios), int(ctx.cambios.get(lado, 0))), 'banco': banco, 'figura': figura, 'dt': dt[0] or "Sin DT conocido",
             'atajadas': ctx.atajadas, 'remates': remates}
    _ultima.update(marca=marca, datos=datos)
    return datos


# ════════════════════════════════════════════════════════════ dibujo
def _del_taller(k: tuple, crear) -> Optional[pygame.Surface]:
    """Un dibujo que se hace en el hilo de vinetas.py; None mientras tanto (abrir la ventana no traba)."""
    if k not in M._CAPAS:
        V.encargar(k, lambda: M.capa(k, crear))
        return None
    return M.capa(k, crear)


def _cara(reparto, j, lado: str) -> Optional[pygame.Surface]:
    """Cabeza y pecho de su muñeco, con su camiseta."""
    p = reparto.de(j, lado)

    def crear():
        s = V.figura(p, 'pose', 330)
        caja = s.subsurface((0, 0, s.get_width(), 34)).get_bounding_rect()      # lo de más arriba es la cabeza
        o = pygame.Surface((96, 92), pygame.SRCALPHA)
        o.blit(s, (48 - caja.centerx, 0))
        return o
    return _del_taller(('cara rival', p.clave), crear)


def _tarjeta(s, x: int, y: int, color) -> None:
    pygame.draw.rect(s, M.PAPEL, (x - 2, y - 2, 17, 22))
    pygame.draw.rect(s, color, (x, y, 13, 18))
    pygame.draw.rect(s, M.TINTA, (x, y, 13, 18), 2)


def _balon(s, x: int, y: int) -> None:
    pygame.draw.circle(s, M.TINTA, (x, y), 9)
    pygame.draw.circle(s, M.PAPEL, (x, y), 7)
    pygame.draw.circle(s, M.TINTA, (x, y), 3)


def _flecha(s, x: int, desde: int, hasta: int, ancho: int, color) -> None:
    """Flecha vertical gruesa de `desde` a `hasta`."""
    v = 1 if hasta > desde else -1
    cab = min(abs(hasta - desde), round(ancho * .8)) * v
    a, b = ancho // 2, round(ancho * .27)
    M.poligono(s, [(x - b, desde), (x + b, desde), (x + b, hasta - cab), (x + a, hasta - cab), (x, hasta), (x - a, hasta - cab), (x - b, hasta - cab)],
               color)


def _filas(lugares: list) -> dict:
    """y de la formación -> 0..1 repartido en filas parejas: que nadie tape a nadie."""
    ys = sorted({round(y, 3) for _p, _x, y, _d in lugares})
    grupos: list = []
    for y in ys:
        if grupos and y - grupos[-1][0] < .075:
            grupos[-1].append(y)
        else:
            grupos.append([y])
    n = max(1, len(grupos) - 1)
    return {y: i / n for i, g in enumerate(grupos) for y in g}


def _cancha(screen, d: dict, reparto, lado: str, z: pygame.Rect) -> None:
    M.vineta(screen, z, (236, 236, 236), borde=3)
    dentro = z.inflate(-6, -6)
    antes = screen.get_clip()
    screen.set_clip(dentro)
    for i in range(0, 8, 2):
        pygame.draw.rect(screen, (226, 226, 226), (z.x, z.y + i * z.height // 8, z.width, z.height // 8))
    linea = (255, 255, 255)
    pygame.draw.line(screen, linea, (z.x, z.y + 60), (z.right, z.y + 60), 4)
    pygame.draw.circle(screen, linea, (z.centerx, z.y + 60), 92, 4)
    pygame.draw.rect(screen, linea, (z.centerx - 190, z.bottom - 118, 380, 130), 4)
    pygame.draw.rect(screen, linea, (z.centerx - 90, z.bottom - 50, 180, 60), 4)
    tercio = z.width / 3

    def centro(c):
        return round(z.x + tercio * (c + .5))
    # por dónde ataca (tinta clara, hacia arriba) y por dónde entrarle (el único rojo, hacia abajo)
    a, f = d['ataca'], d['flojo']
    junto = 56 if a == f else 0                                 # si es el mismo carril, una al lado de la otra
    _flecha(screen, centro(a) - junto, z.y + 400, z.y + 40, 190 - junto, (192, 192, 192))
    _flecha(screen, centro(f) + junto, z.y + 210, z.bottom - 96, 150 - junto // 2, M.ROJO)
    screen.set_clip(antes)

    filas = _filas(d['lugares'])
    y0, y1 = z.y + 40, z.bottom - 116
    por_fila: dict = {}
    for q in d['lugares']:
        por_fila.setdefault(filas[round(q[2], 3)], []).append(q)
    for u, js in sorted(por_fila.items()):
        js.sort(key=lambda q: q[1])
        n = len(js)
        xs = [z.centerx + max(-.5, min(.5, (q[1] - .5) * 1.2)) * (z.width - 140) for q in js]
        for i in range(1, n):                                   # al menos 132 px entre compañeros de fila
            xs[i] = max(xs[i], xs[i - 1] + 132)
        corre = max(0, xs[-1] - (z.right - 68))
        xs = [v - corre for v in xs]
        for q, cx in zip(js, xs):
            _uno(screen, d, q, round(cx), round(y0 + (y1 - y0) * u), reparto, lado)
    M.etiqueta(screen, f"Ataca más por {'el centro' if a == 1 else 'su ' + CARRILES[a]} ({d['parte'][a]} %)", (z.x + 10, z.y + 10), 16)


def _uno(screen, d: dict, q: tuple, cx: int, y: int, reparto, lado: str) -> None:
    """Un puesto: cara, nota, nombre, piernas y lo que le ha pasado. `y`: arriba de la cabeza."""
    p, _x, _y, f = q
    placa = pygame.Rect(cx - 62, y + 66, 124, 24)
    if f is None:
        b = d['huecos'].get((_x, _y))
        for i in range(12):
            pygame.draw.arc(screen, M.TINTA, (cx - 30, y + 2, 60, 60), i * .5236, i * .5236 + .3, 3)
        if b is not None and b['roja']:
            _tarjeta(screen, cx - 7, y + 23, M.ROJO)
        else:
            M.texto(screen, "+" if b is not None else "?", (cx, y + 33), 40, 'titulo', M.TINTA, 'center')
        pygame.draw.rect(screen, M.PAPEL, placa)
        pygame.draw.rect(screen, M.TINTA, placa, 2)
        t = f"{b['nombre']} {RJ.texto(b['minuto'])}'" if b is not None else "Vacío"
        M.texto(screen, t, placa.center, 16, 'negrita', M.TINTA, 'center', placa.width - 8, 14)
        return
    img = _cara(reparto, f['j'], lado)
    if img is None:
        pygame.draw.circle(screen, M.PAPEL, (cx, y + 36), 28)
        pygame.draw.circle(screen, M.TINTA, (cx, y + 36), 28, 3)
        M.texto(screen, reparto.dorsal(f['j'], lado), (cx, y + 37), 28, 'titulo', M.TINTA, 'center')
    else:
        screen.blit(img, (cx - img.get_width() // 2, y - 4), (0, 0, img.get_width(), 72))
    # nombre con su número, y debajo las piernas que le quedan
    pygame.draw.rect(screen, M.TINTA, placa)
    M.texto(screen, f"{reparto.dorsal(f['j'], lado)} {f['nombre']}".strip(), placa.center, 17, 'negrita', M.PAPEL, 'center', placa.width - 8, 14)
    barra = pygame.Rect(placa.x, placa.bottom, placa.width, 9)
    pygame.draw.rect(screen, M.TINTA, barra)
    pygame.draw.rect(screen, M.PAPEL, barra.inflate(-4, -4))
    pygame.draw.rect(screen, M.TINTA if f['energia'] < FUNDIDO else M.GRIS if f['energia'] < CANSADO else (150, 150, 150),
                     (barra.x + 2, barra.y + 2, round((barra.width - 4) * f['energia'] / 100), barra.height - 4))
    # la nota: blanca lo normal, negra si está fino
    r = pygame.Rect(cx + 26, y + 38, 38, 26)
    bien = f['nota'] >= 7
    pygame.draw.rect(screen, M.TINTA if bien else M.PAPEL, r)
    pygame.draw.rect(screen, M.PAPEL if bien else M.TINTA, r, 2)
    M.texto(screen, f"{f['nota']:.1f}", r.center, 19, 'negrita', M.PAPEL if bien else M.TINTA, 'center')
    if f['amarilla']:
        _tarjeta(screen, cx - 56, y + 45, V.CARTA)
    for g in range(min(3, f['goles'])):
        _balon(screen, cx + 36 + g * 15, y + 24)
    if f['entro']:                                              # entró de cambio
        r = pygame.Rect(cx - 66, y + 8, 36, 34)
        pygame.draw.rect(screen, M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2)
        M.poligono(screen, [(r.centerx, r.y + 5), (r.centerx - 8, r.y + 16), (r.centerx + 8, r.y + 16)], M.TINTA)
        M.texto(screen, f"{RJ.texto(f['entro'])}'", (r.centerx, r.bottom - 10), 15, 'negrita', M.TINTA, 'center')


def _figura(screen, d: dict, reparto, lado: str, z: pygame.Rect) -> None:
    """Su mejor hombre, en grande."""
    M.vineta(screen, z, M.TONO, borde=3)
    f = d['figura']
    antes = screen.get_clip()
    screen.set_clip(z.inflate(-6, -6))
    M.velocidad(screen, z, (z.x + 130, z.y + 110), 9, 22, M.TINTA, .5)
    if f is not None:
        p = reparto.de(f['j'], lado)
        img = _del_taller(('figura rival', p.clave), lambda: V.figura(p, 'brazos', 480))
        if img is not None:
            screen.blit(img, img.get_rect(midtop=(z.x + 130, z.y + 14)))
    screen.set_clip(antes)
    x, w = z.x + 262, z.width - 262 - 14
    pygame.draw.rect(screen, M.PAPEL, (x - 10, z.y + 3, z.right - x + 7, z.height - 6))
    pygame.draw.line(screen, M.TINTA, (x - 10, z.y + 3), (x - 10, z.bottom - 4), 3)
    M.texto(screen, "Su figura hoy", (x + 2, z.y + 24), 19, 'negrita', M.GRIS, 'midleft', w)
    if f is None:
        return
    M.texto(screen, f"{f['nota']:.1f}", (x, z.y + 78), 78, 'titulo', M.TINTA, 'midleft')
    y = z.y + 136
    M.texto(screen, f['nombre'], (x + 2, y), 32, 'titulo', M.TINTA, 'midleft', w, 18)
    k = f['k']
    hechos = [(f['goles'], "gol", "goles"), (f['asist'], "asistencia", "asistencias"), (d['atajadas'].get(k, 0), "atajada", "atajadas"),
              (d['remates'].get(k, 0), "remate", "remates")]
    dice = [f"{n} {uno if n == 1 else varios}" for n, uno, varios in hechos if n][:2] or ["El de más cartel, por ahora" if f['nota'] <= 6 else "Aparece en todas"]
    for t in dice + [f"Le queda {round(f['energia'])} % de piernas"]:
        y += 26
        M.texto(screen, t, (x + 2, y + 4), 18, 'texto', M.TINTA, 'midleft', w, 14)


def _plan(screen, estado: dict, d: dict, eq, z: pygame.Rect) -> None:
    """El DT, a qué juega y qué tan lanzado está."""
    from alpha_football.estilos import NOMBRE_ESTILO
    M.vineta(screen, z, borde=3)
    M.texto(screen, d['dt'], (z.x + 14, z.y + 24), 24, 'negrita', M.TINTA, 'midleft', 250, 16)
    M.texto(screen, f"{d['formacion']} · {NOMBRE_ESTILO.get(d['estilo'], d['estilo'])}", (z.right - 14, z.y + 24), 20, 'negrita', M.TINTA, 'midright', 186, 14)
    ment = (estado.get('sim_ment') or {}).get(getattr(eq, 'id', None), 'normal')
    n = MENTALIDADES.index(ment) if ment in MENTALIDADES else 2
    w = (z.width - 28) / 5
    for i in range(5):
        r = pygame.Rect(round(z.x + 14 + i * w), z.y + 46, round(w) - 4, 34)
        pygame.draw.rect(screen, M.TINTA if i == n else M.TONO, r)
        M.texto(screen, CORTAS[i], r.center, 16, 'negrita' if i == n else 'texto', M.PAPEL if i == n else M.GRIS, 'center', r.width - 6, 14)


def _cambios(screen, d: dict, reparto, lado: str, z: pygame.Rect) -> None:
    """Izquierda: los que ya movió. Derecha: los que le quedan."""
    M.vineta(screen, z, borde=3)
    medio = z.x + 262
    pygame.draw.line(screen, M.TINTA, (medio, z.y + 10), (medio, z.bottom - 11), 2)
    M.texto(screen, f"Cambios {d['hechos']} de {d['tope']}", (z.x + 14, z.y + 20), 19, 'negrita', M.TINTA, 'midleft')
    y, w = z.y + 48, medio - z.x - 24
    for m, entra, sale in d['cambios'][-6:]:
        M.texto(screen, f"{RJ.texto(m)}'", (z.x + 14, y), 17, 'negrita', M.GRIS, 'midleft', 34, 14)
        t = getattr(entra, 'apellido', '?') + (f" por {getattr(sale, 'apellido', '')}" if hasattr(sale, 'apellido') else "")
        M.texto(screen, t, (z.x + 50, y), 17, 'texto', M.TINTA, 'midleft', w - 36, 14)
        y += 25 if len(d['cambios']) < 6 else 20
    if not d['cambios']:
        M.parrafo(screen, "Todavía no mueve el banco.", (z.x + 14, y - 12, w, 60), 17, 'texto', M.GRIS)
    M.texto(screen, "En el banco", (medio + 12, z.y + 20), 19, 'negrita', M.TINTA, 'midleft')
    y = z.y + 48
    for j in d['banco'][:5]:
        M.texto(screen, getattr(j, 'posicion', ''), (medio + 12, y), 15, 'negrita', M.GRIS, 'midleft')
        M.texto(screen, getattr(j, 'apellido', '?'), (medio + 52, y), 17, 'texto', M.TINTA, 'midleft', z.right - medio - 104, 14)
        M.texto(screen, getattr(j, 'overall', ''), (z.right - 14, y), 18, 'negrita', M.TINTA, 'midright')
        y += 25
    if not d['banco']:
        M.texto(screen, "No le queda nadie.", (medio + 12, y), 17, 'texto', M.GRIS, 'midleft', z.right - medio - 24)


def dibujar(screen, estado: dict, eq: Any, lado: str, reparto, panel: pygame.Rect, volver: pygame.Rect, mouse_pos) -> None:
    nombre = getattr(eq, 'corto', None) or getattr(eq, 'nombre', '') or '?'
    M.ventana(screen, panel, "")
    img = V.insignia(eq, 38)
    screen.blit(img, img.get_rect(center=(panel.x + 34, panel.y + 25)))
    M.texto(screen, f"Rival en vivo: {nombre}", (panel.x + 62, panel.y + 25), 28, 'titulo', M.PAPEL, 'midleft', 740)
    gl, gv = estado.get('sim_goles_l', 0), estado.get('sim_goles_v', 0)
    suyos, tuyos = (gl, gv) if lado == 'l' else (gv, gl)
    como = "te va ganando" if suyos > tuyos else "va perdiendo" if suyos < tuyos else "van empatados"
    M.texto(screen, f"Minuto {RJ.texto(estado.get('sim_minuto', 0))}, {como} {suyos}-{tuyos}", (panel.right - 18, panel.y + 25), 21, 'negrita', M.PAPEL,
            'midright', 380)
    d = leer(estado, eq, lado)
    x, y = panel.x + 14, panel.y + 60
    cancha = pygame.Rect(x, y, 734, 564)
    _cancha(screen, d, reparto, lado, cancha)
    pie = pygame.Rect(x, cancha.bottom + 8, cancha.width, 50)
    pygame.draw.rect(screen, M.TINTA, pie)
    donde = "por el centro" if d['flojo'] == 1 else f"por su {CARRILES[d['flojo']]}"
    r = pygame.Rect(pie.x, pie.y, M.fuente(21, 'negrita').size(f"Éntrale {donde}")[0] + 32, pie.height)
    pygame.draw.rect(screen, M.ROJO, r)
    M.texto(screen, f"Éntrale {donde}", r.center, 21, 'negrita', M.PAPEL, 'center')
    M.texto(screen, d['porque'][:1].upper() + d['porque'][1:], (r.right + 16, pie.centery), 19, 'negrita', M.PAPEL, 'midleft', pie.right - r.right - 28, 14)
    x2 = cancha.right + 12
    w2 = panel.right - 14 - x2
    _figura(screen, d, reparto, lado, pygame.Rect(x2, y, w2, 250))
    _plan(screen, estado, d, eq, pygame.Rect(x2, y + 260, w2, 94))
    _cambios(screen, d, reparto, lado, pygame.Rect(x2, y + 364, w2, 200))
    M.boton(screen, volver, "Volver al partido (R)", volver.collidepoint(mouse_pos), px=22)
