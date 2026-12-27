# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA CHARLA, EN PANTALLA
Tu técnico frente al vestuario: tres tonos, y después cómo le cayó a cada uno. Las reglas están en charla.py.
Teclado: ← → tono · 1 2 3 (4) o Enter lo dice · Esc sin charla.
La charla final (con el descenso encima) usa la misma pantalla con cuatro opciones: abrir_final.

- abrir(...) arma la charla · paso(screen, d, estado, teclas, clic, ratón, decir) la atiende y la dibuja: True al terminar.
"""
from __future__ import annotations

import logging
import math
import random
from dataclasses import replace

import pygame

from alpha_football import charla as CH, sonidos
from alpha_football.ciudad import talla_estadio
from alpha_football.data import charlas as TX
from alpha_football.ui import botones_mando as PAD, esqueleto as E, fondos, gol_animado as G, manga as M, marioneta, muneco as Y, navegacion, personajes as PJ, vineta_viva as VV, vinetas as V
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.muneco import ruido

logger = logging.getLogger(__name__)

R_ESCENA = pygame.Rect(20, 64, 1240, 434)
R_SIN = M.R_VOLVER
R_LISTA = pygame.Rect(20, 508, 836, 198)
R_EFECTO = pygame.Rect(868, 508, 392, 132)
R_SEGUIR = pygame.Rect(868, 650, 392, 56)
# el equipo entero alrededor del técnico: (x, piso, escala) dentro de la escena; los primeros son los mejores
CERCA = ((382, 446, .43), (862, 446, .43), (226, 452, .44), (1018, 452, .44))
FONDO = ((478, 380, .33), (764, 380, .33), (312, 378, .33), (926, 378, .33), (150, 376, .33), (1088, 376, .33))
ESPALDAS = ((64, 640, .80), (1174, 640, .80))
DT = (617, 572, .76)
MS_GENTE = 80                    # cada cuánto se vuelve a pintar al equipo: son muchos y se mueven despacio
QUIETOS = ('cruzado', 'parado', 'pose', 'cruzado', 'parado', 'pose')
GESTO = {None: (POSES['muestra'], POSES['parado'], 900), 'calmar': (POSES['muestra'], G.ESPERA, 700),
         'exigir': (POSES['senala'], POSES['tarjeta'], 330), 'motivar': (G.ALZA_PUNO, G.BAJA_PUNO, 260)}
TITULO = {'ganando': "Vas ganando", 'empate': "Van empatados", 'perdiendo': "Vas perdiendo"}


# charla final: la mano al pecho, el puño apretado sin festejo y la cabeza baja
PECHO = E._pose(pies=(-44, 46, 2), gi=18, ca=6, mano1=(6, -115, 1), manos=('abierta', 'suelta'))
PUNO = E._pose(pies=(-50, 52, 3), gi=20, ca=2, mano1=(-20, -105, 1), manos=('puño', 'puño'))
APRIETA = {**POSES['muestra'], 'bo': 0}
CABIZBAJO = {**POSES['parado'], 'ca': 24, 'to': 5}
FIESTA = ((G.ALZA_PUNO, G.BAJA_PUNO), (G.ABRE, G.ABRE2), (POSES['euforia'], G.ABRE2))
LUZ = {'descendido': ((105, 130, 195), (0, 0, 12)), 'salvado': ((255, 238, 208), (18, 8, 0))}      # (tinte, lo que se suma)


def rect_tono(i: int, n: int = 3) -> pygame.Rect:
    ancho = (1240 - 14 * (n - 1)) // n
    return pygame.Rect(20 + i * (ancho + 14), 508, ancho, 198)


def abrir(estado: dict, momento: str, once: list, rival, dif: int = 0, fav: int = 0, reparto=None, lado: str = 'l',
          de_que: list = ()) -> dict:
    """`once`: los que están escuchando. `dif`: por cuántos goles vas (en el descanso). `de_que`: charla.contextos."""
    cap = reparto.capitanes.get(lado) if reparto is not None else None                    # el de la cinta, siempre al frente
    todos = sorted(once, key=lambda j: (j is not cap, -int(getattr(j, 'overall', 0) or 0)))[:len(CERCA) + len(FONDO) + len(ESPALDAS)]
    todos = todos[:len(CERCA)] + todos[len(CERCA) + len(ESPALDAS):] + todos[len(CERCA):len(CERCA) + len(ESPALDAS)]      # los de espaldas, al final
    return {'momento': momento, 'talla': talla_estadio(estado, estado.get('mi_equipo')), 'dif': dif, 'fav': fav, 'rival': getattr(rival, 'nombre', ''), 'cursor': 0, 'res': None, 'desde': pygame.time.get_ticks(),
            'frases': CH.elegir_frases(estado, momento, dif, fav, de_que, getattr(rival, 'nombre', '')) if momento != 'final' else {},
            'n': random.randrange(60), 'oscuras': random.choice(TX.A_OSCURAS[momento]), 'once': list(once), 'todos': todos, 'dt': V.tecnico(estado),
            'gente': [reparto.de(j, lado) for j in todos] if reparto is not None else []}


def abrir_final(estado: dict, sit: str, once: list, rival, marcador: tuple, reparto=None, lado: str = 'l') -> dict:
    """La charla al pitazo: `sit` de charla.situacion_descenso y `marcador` (tus goles, los del rival)."""
    d = abrir(estado, 'final', once, rival, marcador[0] - marcador[1], reparto=reparto, lado=lado)
    boca = {'salvado': 'sonrisa'}.get(sit, 'seria')
    d['gente'] = [_con_cara(p, boca, 'risuena' if sit == 'salvado' else None) for p in d['gente']]
    d.update(sit=sit, marcador=marcador, opciones=CH.OPCIONES_FINAL[sit], frases={o: CH.frase_final(estado, sit, o) for o in CH.OPCIONES_FINAL[sit]})
    return d


def _con_cara(p, boca: str, mirada=None):
    """La misma persona con otro gesto (clave aparte: sus piezas se guardan por clave)."""
    rasgos = {**p.rasgos, 'boca': boca, **({'mirada': mirada} if mirada else {})}
    return replace(p, rasgos=rasgos, clave=p.clave + (boca, mirada))


def _pose_final(sit: str, i: int, r, t: float) -> dict:
    """El ánimo de cada uno según la situación. `r` None: todavía no ha hablado el técnico."""
    t += i * 370
    if sit == 'descendido':                                       # nadie salta ni levanta los brazos
        if r is not None and r > 0:
            return VV._vaiven(*((PECHO, PECHO) if i % 3 == 0 else (POSES['cruzado'], POSES['cruzado']) if i % 3 == 1
                                else (POSES['parado'], CABIZBAJO)), t, 1600)
        if i % 3 == 1 and (r is None or r < 0):
            return VV._vaiven(POSES['lamento'], {**POSES['lamento'], 'ca': 28, 'to': 12}, t, 1500)
        return VV._vaiven(POSES['abatido'], CABIZBAJO, t, 1700)
    if sit == 'salvado':                                          # fiesta desde el principio
        if r is None or r > 0:
            return VV._vaiven(*FIESTA[i % 3], t, 300)
        return VV._vaiven(POSES['cruzado'], POSES['parado'], t, 1100)
    if r is None or r == 0:
        return VV._vaiven(POSES['parado' if i % 2 else 'cruzado'], CABIZBAJO, t, 1400)
    if r > 0:
        return VV._vaiven(APRIETA, POSES['parado'], t, 800) if i % 2 else VV._vaiven(PUNO, APRIETA, t, 700)
    return VV._vaiven(POSES['abatido'], CABIZBAJO, t, 1200)


def _dt_final(d: dict, t: float) -> tuple:
    """(persona, pose) del técnico: sonríe si se salvaron, triste o sereno si no; bravo solo en la bronca."""
    sit, op = d['sit'], d['res']['tono'] if d['res'] else None
    if op == 'bronca':
        return _con_cara(d['dt'], 'dientes', 'fiera'), VV._vaiven(*GESTO['exigir'][:2], t, GESTO['exigir'][2])
    if sit == 'salvado':
        a, b, ms = (PECHO, APRIETA, 900) if op == 'jamas' else (POSES['euforia'], G.ABRE2, 420)
        return _con_cara(d['dt'], 'sonrisa', 'risuena'), {**VV._vaiven(a, b, t, ms), 'bo': 0}
    if sit == 'descendido':
        a, b = (PECHO, {**PECHO, 'ca': 16}) if op in ('cara', 'llora', 'regreso') else (POSES['abatido'], CABIZBAJO)
    else:
        a, b = (PECHO, CABIZBAJO) if op in ('cara', 'gente', 'familia') else (POSES['parado'], APRIETA)
    return _con_cara(d['dt'], 'seria', 'tranquila'), {**VV._vaiven(a, b, t, 1500), 'bo': 0}


def _dt(d: dict, tono, t: float) -> tuple:
    if d['momento'] == 'final':
        return _dt_final(d, t)
    a, b, ms = GESTO[tono]
    return d['dt'], VV._vaiven(a, b, t, ms)


def _repartir(d: dict) -> tuple:
    """([(índice, persona, sitio)] de los que se ven de frente, de atrás hacia adelante; y los que están de espaldas)."""
    gente = list(enumerate(d['gente']))
    n = max(0, len(gente) - len(ESPALDAS)) if len(gente) > len(CERCA) + len(ESPALDAS) else len(gente)
    frente = [(i, p, s) for (i, p), s in zip(gente[:n], CERCA + FONDO)]
    return frente[len(CERCA):] + frente[:len(CERCA)], [(i, p, s) for (i, p), s in zip(gente[n:], ESPALDAS)]


def _pose(i: int, r, t: float, sit=None) -> dict:
    if sit:
        return _pose_final(sit, i, r, t)
    if not r:
        q = POSES[QUIETOS[i % len(QUIETOS)]]
        return VV._vaiven(q, {**q, 'to': q.get('to', 0) + 3, 'ca': q.get('ca', 0) + 4}, t + i * 400, 900)
    if r > 0:
        return VV._vaiven(*((G.ALZA_PUNO, G.BAJA_PUNO) if i % 2 else (G.ABRE, G.ABRE2)), t + i * 130, 300)
    return VV._vaiven(POSES['abatido'], POSES['lamento'], t + i * 300, 1100)


def _actuar(d: dict, tono, reac: dict):
    """Todos los movimientos, para dejar listas las piezas antes de mostrarlas."""
    def f(c, t):
        c.muneco(*_dt(d, tono, t), 0)
        for i, p, (x, _y, _z) in _repartir(d)[0]:
            c.muneco(p, _pose(i, reac.get(i), t, d.get('sit')), 0, espejo=x > DT[0])
    return f


def _de_espaldas(p, r, espejo: bool, sit=None) -> pygame.Surface:
    """El compañero que tapa la esquina: de espaldas, en sombra."""
    pose = 'puno' if (r or 0) > 0 else 'abatido' if (r or 0) < 0 else 'pose'
    if sit == 'descendido':
        pose = 'parado' if (r or 0) > 0 else 'abatido'
    elif sit == 'salvado':
        pose = 'puno' if r is None or r > 0 else 'cruzado'
    elif sit and pose == 'puno':
        pose = 'muestra'
    z = ESPALDAS[0][2]

    def crear():
        k = z * 1.5
        c = Y.Tinta((round(900 * k), round(1000 * k)), (-k if espejo else k, 0, 0, k, 450 * k, 960 * k))
        q = POSES[pose]
        h, talla = Y.huesos({**q, 'x': 0}, Y._talla(p)), Y._talla(p)
        with c.con(0, h['cadera'][1] - Y.PISO, 0, talla * Y.ALTO):
            Y.figura(c, p, q, espejo=espejo, espalda=True, testa=lambda q: PJ.nuca(q, p.rasgos))
        c.s.fill((120, 120, 120, 255), special_flags=pygame.BLEND_RGBA_MULT)
        s = Y.filo(c.s, 5, (225, 225, 225))
        return pygame.transform.smoothscale(s, (round(900 * z), round(1000 * z)))
    return M.capa(('charla espaldas', p.clave, pose, espejo), crear)


def _luz(tam: tuple, x: int, ancho: int, alfa: int) -> pygame.Surface:
    """La lámpara del vestuario: un cono suave que cae sobre el técnico."""
    s = pygame.Surface((tam[0] // 4, tam[1] // 4), pygame.SRCALPHA)
    for k in range(10):
        q, capa = 1 - k * .085, pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(capa, (255, 255, 255, alfa // 10), [((x - 50 * q) / 4, 0), ((x + 50 * q) / 4, 0), ((x + ancho * q) / 4, tam[1] / 4), ((x - ancho * q) / 4, tam[1] / 4)])
        s.blit(capa, (0, 0))
    return pygame.transform.smoothscale(s, tam)


def _vestuario(talla: str = '') -> pygame.Surface:
    """El vestuario a media luz, el de tu club: el fondo pintado o, si falta, casilleros con camisetas colgadas."""
    r = R_ESCENA
    s = pygame.Surface(r.size)
    s.fill((40, 40, 40))
    with fondos.estadio(talla):
        pintado = fondos.poner(s, 'vestuario', (-30, -190, r.width + 60, (r.width + 60) * .625), (0, 95))
    if not pintado:
        for i in range(15):
            x = 8 + i * 84
            pygame.draw.rect(s, (92, 92, 92), (x, 20, 78, 300))
            pygame.draw.rect(s, (30, 30, 30), (x, 20, 78, 300), 3)
            pygame.draw.rect(s, (52, 52, 52), (x + 8, 70, 62, 220))
            M.poligono(s, [(x + 20, 92), (x + 58, 92), (x + 72, 122), (x + 58, 130), (x + 58, 190), (x + 20, 190), (x + 20, 130), (x + 6, 122)], (150, 150, 150))
        pygame.draw.rect(s, (24, 24, 24), (0, 318, r.width, 16))
        pygame.draw.rect(s, (110, 110, 110), (0, 334, r.width, 100))
    s.blit(_luz(r.size, DT[0], 420, 120), (0, 0))
    return s


def _penumbra(tam: tuple) -> pygame.Surface:
    """Los costados y el pie, a oscuras."""
    s = pygame.Surface((62, 22), pygame.SRCALPHA)
    for x in range(62):
        for y in range(22):
            lado = min(1, abs(x - 30.5) / 31)
            s.set_at((x, y), (0, 0, 0, round(min(200, 170 * lado ** 2.2 + 60 * max(0, y - 14) / 8))))
    return pygame.transform.smoothscale(s, tam)


_capas: dict = {}


def _al_dia(cual: str, firma: tuple, tam: tuple, pintar) -> pygame.Surface:
    """La capa `cual`, repintada solo si cambió su firma."""
    s, antes = _capas.get(cual, (None, None))
    if s is None or s.get_size() != tam:
        s, antes = pygame.Surface(tam), None
    if antes != firma:
        pintar(s)
        _capas[cual] = (s, firma)
    return s


def _equipo(d: dict, tam: tuple, tono, reac: dict, t: float) -> pygame.Surface:
    """El vestuario con todos menos el técnico: los de atrás se repintan la mitad de las veces."""
    frente, espaldas = _repartir(d)
    firma, corte = (id(d), tuple(reac.items())), len(frente) - len(CERCA)

    def uno(s, i, p, sitio):
        x, y, z = sitio
        pygame.draw.ellipse(s, (18, 18, 18), (x - 150 * z, y - 9, 300 * z, 20))
        marioneta.de(p, x > DT[0]).dibujar(s, _pose(i, reac.get(i), t, d.get('sit')), x, y, z)

    def lejos(s):
        s.blit(M.capa(('vestuario', d.get('talla', '')), lambda: _vestuario(d.get('talla', ''))), (0, 0))
        lineas = tono in ('exigir', 'motivar')
        if d.get('sit'):                                          # en la final: solo la bronca y la fiesta
            lineas = d['sit'] == 'salvado' or (d['res'] or {}).get('tono') == 'bronca'
        if lineas:
            _fuerza(s, tono or 'motivar', t)
        for q in frente[:max(0, corte)]:
            uno(s, *q)
        s.blit(M.capa(('charla lejos', tam), lambda: _velo(tam, 60)), (0, 0))

    def todos(s):
        s.blit(_al_dia('lejos', firma + (int(t // (2 * MS_GENTE)),), tam, lejos), (0, 0))
        for q in frente[max(0, corte):]:
            uno(s, *q)
        s.blit(M.capa(('charla penumbra', tam), lambda: _penumbra(tam)), (0, 0))
        for i, p, (x, y, z) in espaldas:
            img = _de_espaldas(p, reac.get(i), x > DT[0], d.get('sit'))
            s.blit(img, (x - img.get_width() // 2, y - round(960 * z) + round(4 * math.sin(t / 700 + i))))
    return _al_dia('todos', firma + (int((t + MS_GENTE / 2) // MS_GENTE),), tam, todos)


def _fuerza(s, tono: str, t: float) -> None:
    """Líneas que salen del técnico cuando aprieta o levanta: nacen de un golpe y tiemblan."""
    x, y = DT[0], 170
    for i in range(34):
        a = 2 * math.pi * (i + ruido(i + 3) * .7) / 34
        de, g = 190 + 110 * ruido(i + 40) + 16 * math.sin(t / 60 + i), .010 + .020 * ruido(i + 9)
        M.poligono(s, [(x + math.cos(a) * de, y + math.sin(a) * de), (x + math.cos(a - g) * 900, y + math.sin(a - g) * 900),
                       (x + math.cos(a + g) * 900, y + math.sin(a + g) * 900)], M.ROJO if tono == 'exigir' and i % 3 == 0 else M.PAPEL)


def _velo(tam: tuple, fuerza: int) -> pygame.Surface:
    s = pygame.Surface(tam, pygame.SRCALPHA)
    s.fill((0, 0, 0, fuerza))
    return s


def _tecnico(screen, r: pygame.Rect, d: dict, tono, t: float) -> None:
    """El técnico en primer plano, con el polvo flotando en la luz."""
    x, y, z = DT
    persona, pose = _dt(d, tono, t)
    marioneta.de(persona, False).dibujar(screen, pose, r.x + x, r.y + y, z)
    for i in range(16):
        u = (t / 9000 + ruido(i + 5)) % 1
        px, py = r.x + x + (ruido(i + 60) - .5) * 420 + 16 * math.sin(t / 900 + i), r.y + r.height * (1 - u)
        pygame.draw.circle(screen, (235, 235, 235), (px, py), 1 + i % 2)


def _globo(screen, t: str) -> None:
    """Lo que dice el técnico."""
    r = pygame.Rect(R_ESCENA.x + 772, R_ESCENA.y + 12, 356, 88)              # arriba de las cabezas, al lado del técnico
    pts = [(r.x + 4, r.y + 40), (r.x - 40, r.y + 84), (r.x + 34, r.bottom - 6)]
    pygame.draw.rect(screen, M.TINTA, r.inflate(8, 8), border_radius=30)
    M.poligono(screen, [(pts[0][0] - 2, pts[0][1] - 7), (pts[1][0] - 11, pts[1][1] + 5), (pts[2][0] + 4, pts[2][1] + 9)], M.TINTA)
    pygame.draw.rect(screen, M.PAPEL, r, border_radius=26)
    M.poligono(screen, pts, M.PAPEL)
    ls, px = M.lineas_que_caben(t, r.width - 36, 24, 'negrita', 4, 17)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.centerx, r.centery + round((i - (len(ls) - 1) / 2) * px * 1.12)), px, 'negrita', ancla='center')


def _tarjeta(screen, i: int, tono: str, d: dict, elegida: bool) -> None:
    r = rect_tono(i)
    M.vineta(screen, r, M.TINTA if elegida else M.PAPEL)
    letra, suave = (M.PAPEL, M.GRIS_CLARO) if elegida else (M.TINTA, M.GRIS)
    if elegida:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 10, r.height))
    navegacion.registrar(r, CH.NOMBRE[tono])
    PAD.numero(screen, i + 1, (r.right - 34, r.y + 34), 48, suave, elegida)
    M.texto(screen, CH.NOMBRE[tono], (r.x + 28, r.y + 36), 50, 'titulo', letra, 'midleft')
    M.parrafo(screen, CH.PARA_QUE[tono], (r.x + 28, r.y + 66, r.width - 56, 50), 18, 'texto', letra)
    M.parrafo(screen, f"«{d['frases'][tono]}»", (r.x + 28, r.y + 120, r.width - 56, 74), 19, 'negrita', letra)


def _opcion(screen, i: int, op: str, elegida: bool) -> None:
    r = rect_tono(i, 4)
    nombre, para_que = CH.FINALES[op][:2]
    M.vineta(screen, r, M.TINTA if elegida else M.PAPEL)
    letra, suave = (M.PAPEL, M.GRIS_CLARO) if elegida else (M.TINTA, M.GRIS)
    if elegida:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 10, r.height))
    navegacion.registrar(r, nombre)
    PAD.numero(screen, i + 1, (r.right - 30, r.y + 30), 40, suave, elegida)
    ls, px = M.lineas_que_caben(nombre, r.width - 48, 36, 'titulo', 2, 22)
    for k, ln in enumerate(ls):
        M.texto(screen, ln, (r.x + 24, r.y + 62 + k * px), px, 'titulo', letra, 'midleft')
    M.parrafo(screen, para_que, (r.x + 24, r.y + 128, r.width - 40, 66), 17, 'texto', letra)


def _resultado(screen, d: dict, mouse_pos) -> None:
    res = d['res']
    M.vineta(screen, R_LISTA)
    ancho, alto = (R_LISTA.width - 20) // 3, (R_LISTA.height - 16) // 4
    for i, (j, r) in enumerate(res['reacciones'][:12]):
        q = pygame.Rect(R_LISTA.x + 10 + (i // 4) * ancho, R_LISTA.y + 8 + (i % 4) * alto, ancho - 6, alto - 4)
        caja = pygame.Rect(q.x + 4, q.centery - 17, 46, 34)
        pygame.draw.rect(screen, M.TINTA if r > 0 else M.ROJO if r < 0 else M.PISTA, caja)
        M.texto(screen, f"{r:+d}" if r else "0", caja.center, 20, 'negrita', M.PAPEL if r else M.TINTA, 'center')
        M.texto(screen, getattr(j, 'apellido', '') or getattr(j, 'nombre', ''), (caja.right + 10, q.centery - 10), 19, 'negrita', ancla='midleft', ancho=q.right - caja.right - 14, minimo=14)
        M.texto(screen, CH.que_dijo(j, res['tono'], r, i + d['n']), (caja.right + 10, q.centery + 11), 15, 'texto', M.GRIS, 'midleft', q.right - caja.right - 14, 14)
    e = R_EFECTO
    M.vineta(screen, e, M.TINTA)
    M.parrafo(screen, res['texto'], (e.x + 20, e.y + 12, e.width - 40, 62), 26, 'negrita', M.PAPEL)
    M.parrafo(screen, res['efecto'], (e.x + 20, e.y + 78, e.width - 40, 50), 19, 'texto', M.GRIS_CLARO)
    M.boton(screen, R_SEGUIR, "Al bus" if d['momento'] == 'final' else "A la cancha", R_SEGUIR.collidepoint(mouse_pos), principal=True, px=26)


# al vestuario se entra a oscuras: se apaga lo que había, una frase sobre negro y se prende la escena
APAGA, FRASE, PRENDE, LISTO = 700, (520, 1850), 1750, 2550
ESPERA, TOPE = 1500, 10_000             # con la frase encendida se espera a que estén todos dibujados; pasado el tope se entra igual


def _escena(d: dict) -> tuple:
    """(clave, movimientos) de lo que se ve ahora en el vestuario."""
    res = d['res']
    tono = (CH.FINALES[res['tono']][2] if d['momento'] == 'final' else res['tono']) if res else None
    reac = d['reac'] if res else {}
    return (('charla', d['dt'].clave, tuple(p.clave for p in d['gente']), tono, tuple(reac.items()), d.get('sit'), res['tono'] if res else None),
            _actuar(d, tono, reac))


def _alistar(d: dict) -> bool:
    """Manda a pintar el vestuario, el técnico y todos los jugadores; True cuando no falta nadie."""
    clave, actuar = _escena(d)
    frente, espaldas = _repartir(d)
    talla, tam = d.get('talla', ''), R_ESCENA.inflate(-6, -6).size

    def quieto():
        try:
            M.capa(('vestuario', talla), lambda: _vestuario(talla))
            M.capa(('charla lejos', tam), lambda: _velo(tam, 60))
            M.capa(('charla penumbra', tam), lambda: _penumbra(tam))
            for _i, p, (x, _y, _z) in espaldas:
                _de_espaldas(p, None, x > DT[0], d.get('sit'))
        finally:
            d['fondo_listo'] = True
    if not d.get('fondo_listo'):
        V.encargar(('charla fondo', id(d)), quieto, 0)
    if not d.get('revisada'):                                     # las piezas pueden haber salido de la memoria desde la última charla
        d['revisada'] = True
        with marioneta._CANDADO:
            if not all((p.clave, espejo) in marioneta._GUARDADAS
                       for p, espejo in [(_dt(d, None, 0)[0], False)] + [(p, x > DT[0]) for _i, p, (x, _y, _z) in frente]):
                VV._LISTAS.discard(clave)
    lista = VV.alistar(clave, actuar, 2400, 0)
    return lista and bool(d.get('fondo_listo'))


def _entrar(screen, d: dict, estado: dict, teclas: list, clic, mouse_pos) -> bool:
    """Un cuadro de la entrada; True cuando ya se puede hablar. Cualquier tecla o clic la salta,
    pero la luz nunca se prende con el vestuario a medio dibujar."""
    e = d.setdefault('entrada', {'desde': pygame.time.get_ticks(), 'inicio': pygame.time.get_ticks(), 'foto': screen.copy(), 'latidos': 0})
    ahora = pygame.time.get_ticks()
    if not e.get('todos'):
        e['todos'] = _alistar(d) or ahora - e['inicio'] >= TOPE
    t = ahora - e['desde']
    if t >= ESPERA and not e['todos']:                            # el reloj de la entrada se detiene en negro
        t, e['desde'] = ESPERA, ahora - ESPERA
    quieto = not estado.get('animaciones', True) or M.LECTURA['quieto']
    e['salta'] = e.get('salta') or quieto or (t > 150 and bool(teclas or clic))
    if (e['salta'] and e['todos']) or t >= LISTO:
        d['desde'], e['foto'] = ahora, None
        _dibujar(screen, d, estado, mouse_pos)
        return True
    navegacion.modal()
    navegacion.propio()
    if e['latidos'] < 2 and t >= (450, 1250)[e['latidos']]:
        e['latidos'] += 1
        sonidos.tocar('latido')
    if t < PRENDE:
        screen.blit(e['foto'], (0, 0))
        velo = 1.0 if e['salta'] else min(1.0, t / APAGA)
    else:
        _dibujar(screen, d, estado, mouse_pos)
        velo = 1 - (t - PRENDE) / (LISTO - PRENDE)
    negro = M.capa(('charla negro', screen.get_size()), lambda: pygame.Surface(screen.get_size()))
    negro.set_alpha(round(255 * velo))
    screen.blit(negro, (0, 0))
    a, b = FRASE
    luz = 1.0 if e['salta'] else max(0.0, min(1.0, (t - a) / 300, (b - t) / 250))
    if luz:
        gris = round(255 * luz)
        M.texto(screen, d['oscuras'], (screen.get_width() // 2, screen.get_height() // 2), 58, 'titulo', (gris,) * 3, 'center', 1100)
    return False


def paso(screen, d: dict, estado: dict, teclas: list, clic, mouse_pos, decir) -> bool:
    """Un cuadro de la charla. `decir(tono)` aplica las reglas y devuelve lo que pasó (charla.dar)."""
    if not d.get('adentro'):
        d['adentro'] = _entrar(screen, d, estado, teclas, clic, mouse_pos)
        return False
    elegido = None
    opciones = d.get('opciones', CH.TONOS)
    n = len(opciones)
    if d['res'] is None:
        for i in range(n):
            if rect_tono(i, n).collidepoint(mouse_pos) and mouse_pos != d.get('raton'):
                d['cursor'] = i
            if clic and rect_tono(i, n).collidepoint(clic):
                elegido = i
        d['raton'] = mouse_pos
        for k in teclas:
            if k in (pygame.K_LEFT, pygame.K_RIGHT):
                d['cursor'] = (d['cursor'] + (1 if k == pygame.K_RIGHT else -1)) % n
            elif pygame.K_1 <= k < pygame.K_1 + n:
                elegido = k - pygame.K_1
            elif k in navegacion.ACEPTAR:
                elegido = d['cursor']
            elif k == pygame.K_ESCAPE:
                return True
        if clic and R_SIN.collidepoint(clic):
            return True
        if elegido is not None:
            tono = opciones[elegido]
            d['res'], d['desde'] = decir(tono), pygame.time.get_ticks()
            d['reac'] = {i: next((r for q, r in d['res']['reacciones'] if q is j), 0) for i, j in enumerate(d['todos'])}
    elif any(k in navegacion.ACEPTAR + (pygame.K_ESCAPE,) for k in teclas) or (clic and R_SEGUIR.collidepoint(clic)):
        return True
    _dibujar(screen, d, estado, mouse_pos)
    return False


def _dibujar(screen, d: dict, estado: dict, mouse_pos) -> None:
    navegacion.modal()
    navegacion.propio()
    M.papel(screen)
    final, res = d['momento'] == 'final', d['res']
    if final:
        titulo, detalle = CH.TITULO_FINAL[d['sit']], f"Final: {d['marcador'][0]}-{d['marcador'][1]} contra {d['rival']}"
    else:
        g = CH.grupo(d['momento'], d['dif'])
        titulo = "Charla de vestuario"
        detalle = f"Antes de salir contra {d['rival']}" if g == 'previa' else f"Descanso. {TITULO[g]} contra {d['rival']}"
    M.cabecera(screen, titulo, mouse_pos, detalle, r_volver=R_SIN if res is None else None, t_volver="Sin charla")
    M.vineta(screen, R_ESCENA)
    adentro = R_ESCENA.inflate(-6, -6)
    tono = (CH.FINALES[res['tono']][2] if final else res['tono']) if res else None
    reac = d['reac'] if res else {}
    clave, actuar = _escena(d)
    antes = screen.get_clip()
    screen.set_clip(adentro)
    if VV.alistar(clave, actuar, 2400) or d.get('viva'):
        d['viva'] = True                                          # ya hay algo pintado: desde aquí siempre se mueve
        t = pygame.time.get_ticks() - d['desde'] if estado.get('animaciones', True) else 600
        screen.blit(_equipo(d, adentro.size, tono, reac, t), adentro)
        _tecnico(screen, adentro, d, tono, t)
    else:
        screen.blit(M.capa(('vestuario', d.get('talla', '')), lambda: _vestuario(d.get('talla', ''))), adentro)
    if d.get('sit') in LUZ:                                       # azul y oscura al bajar, cálida al salvarse
        tinte, suma = LUZ[d['sit']]
        screen.fill(tinte, adentro, pygame.BLEND_RGB_MULT)
        screen.fill(suma, adentro, pygame.BLEND_RGB_ADD)
    screen.set_clip(antes)
    elegida = res['tono'] if res else d.get('opciones', CH.TONOS)[d['cursor']]
    _globo(screen, d['frases'][elegida])
    if res is not None:
        _resultado(screen, d, mouse_pos)
    elif final:
        for i, op in enumerate(d['opciones']):
            _opcion(screen, i, op, i == d['cursor'])
    else:
        for i, t in enumerate(CH.TONOS):
            _tarjeta(screen, i, t, d, i == d['cursor'])
