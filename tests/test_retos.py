# -*- coding: utf-8 -*-
"""Retos: cada uno se arma y se juega entero, las medallas y el guardado, y las pantallas con teclado y ratón sin
tocar la carrera. Con AF_CAPTURAS=<carpeta> deja una imagen de cada paso."""
import sys, os, copy, json, random, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import importlib
import logging
logging.disable(logging.ERROR)
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save, torneo_libre as TL, retos as R
save.guardar_en_slot = lambda *a, **k: None
TL.CARPETA = tempfile.mkdtemp()

import main as juego                                  # instala el get de eventos por cuadro
from alpha_football.ui import navegacion as NAV, atajos, ayuda, retos_screen as S, torneo_libre_screen as TS, laminas as L

PANTALLAS = {n: importlib.import_module(r).render for n, r in juego.MODULOS_PANTALLA.items()}
CAPTURAS = os.environ.get('AF_CAPTURAS')
RELOJ = [1000]
pygame.time.get_ticks = lambda: RELOJ[0]
pygame.mouse.get_pos = lambda: (0, 0)

def cargar_base():
    return {n: v[0] for n, v in R.clubes_fijos(TS._cargar_clubes).items()}


def huella(clubes):
    """Todo lo que cuenta para jugar (sueldos y cláusulas no: en un reto no se usan)."""
    out = {n: e.to_dict() for n, e in clubes.items()}
    for d in out.values():
        for j in d['jugadores']:
            j.pop('salario', None), j.pop('clausula', None)
    return out


CLUBES = cargar_base()
BASE = huella(CLUBES)

# ══════════════════════════════════════ la lógica
assert len(R.RETOS) == 14 and R.TOTAL_MEDALLAS == 42
for rid, meta in R.RETOS.items():
    assert 1 <= meta['dificultad'] <= 5 and len(meta['medallas']) == 3 and meta['reglas'], rid
    assert meta['lamina'] in L.ESCENAS and meta.get('portada', meta['lamina']) in L.ESCENAS, (rid, meta['lamina'])
    for nombre in meta['clubes']:
        assert nombre in CLUBES, (rid, 'club que no está en la base', nombre)

for rid in R.RETOS:
    random.seed(11)
    t = R.nueva_corrida(rid, CLUBES, '2026-12-25')
    assert R.valida(json.loads(json.dumps(t))), rid          # solo tipos JSON
    if rid == 'mercado':
        assert not R.listo_para_jugar(t)
        of = R.oferta_de(t)
        once = R.once_listo(of, random.Random(1))
        assert len(once) == 11 and sum(R.precio(j) for j in once) <= R.PRESUPUESTO
        assert sum(R.precio(j) for j in R.once_barato(of)) <= R.PRESUPUESTO
        R.poner_once(t, once)
        assert R.listo_para_jugar(t)
    if rid == 'nueve':
        fuera = [k for k, v in t['estado'][t['mio']].items() if v.get('lesion') or v.get('sanc')]
        assert len(R.equipo(t, t['mio']).jugadores) - len(fuera) == 9
    for _ in range(20):                                        # como mucho veinte partidos
        if R.terminado(t):
            break
        if rid == 'penales':
            R.simular_tanda(t)
        else:
            assert R.simular(t), rid
    assert R.terminado(t) and len(t['fin']) == 3, rid
    assert t['fin'] == sorted(t['fin'], reverse=True), (rid, 'una medalla de arriba incluye las de abajo', t['fin'])
    json.dumps(t)

# el reto del día: la misma fecha da lo mismo; otra fecha, otra cosa; siempre posible
a, b = (R.nueva_corrida('diario', CLUBES, '2026-12-25') for _ in range(2))
assert a == b
dias = [R.nueva_corrida('diario', CLUBES, f'2027-01-{d:02d}') for d in range(1, 29)]
assert len({(x['mio'], x['fechas'][0]['partidos'][0]['l']) for x in dias}) > 20
for x in dias:
    sano = [j for j in R.equipo(x, x['mio']).jugadores
            if not (x['estado'].get(x['mio'], {}).get(str(j.id)) or {}).get('lesion')
            and not (x['estado'].get(x['mio'], {}).get(str(j.id)) or {}).get('sanc')]
    assert len(sano) >= 9, x['semilla']
    assert R.simular(x) and R.terminado(x)

# los clubes de la base no se tocan
assert huella(CLUBES) == BASE

# ══════════════════════════════════════ el guardado
assert R.cargar() == {'version': R.VERSION, 'medallas': {}, 'curso': {}} or R.cuantas(R.cargar()) == 0
d = R.cargar()
t = R.nueva_corrida('cerrojo', CLUBES)
t['fin'] = [True, False, False]
assert R.registrar_fin(d, t) == [0] and R.registrar_fin(d, t) == [] and R.cuantas(d) == 1
t['fin'] = [True, True, True]
assert R.registrar_fin(d, t) == [1, 2] and R.cuantas(d) == 3
t['fin'] = [False, False, False]                              # repetir y fallar no quita nada
R.registrar_fin(d, t)
assert R.cuantas(d) == 3
d['curso']['colista'] = R.nueva_corrida('colista', CLUBES)
assert R.guardar(d) and R.cargar() == json.loads(json.dumps(d))
open(R.ruta(), 'w').write('{esto no es json')
assert R.cuantas(R.cargar()) == 0 and os.path.exists(R.ruta() + '.malo')
os.remove(R.ruta() + '.malo')


# ══════════════════════════════════════ las pantallas
def cuadro(e, eventos=(), ms=100):
    RELOJ[0] += ms
    nombre = e['current_screen']
    eventos = NAV.procesar(e, list(eventos), nombre)
    juego._cached_frame_events = eventos
    NAV.empezar()
    destino = PANTALLAS[nombre](screen, e)
    if e.get('ayuda_abierta'):
        ayuda.dibujar(screen, nombre, e)
    atajos.dibujar(screen, nombre, e)
    NAV.terminar(screen, e, nombre)
    if destino:
        e['current_screen'] = destino
    return destino


def avanza(e, ms=100, n=1):
    for _ in range(n):
        cuadro(e, ms=ms)


def tecla(e, k):
    return cuadro(e, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0)])


def foto(nombre):
    if CAPTURAS:
        os.makedirs(CAPTURAS, exist_ok=True)
        pygame.image.save(screen, os.path.join(CAPTURAS, nombre + '.png'))


def ir_a(e, texto):
    """Lleva el foco, solo con las flechas, al botón cuyo texto empieza por `texto`, y da Enter."""
    bl = NAV.blancos()
    meta = next((i for i, b in enumerate(bl) if b['texto'].upper().startswith(texto)), None)
    assert meta is not None, (texto, [b['texto'] for b in bl])
    ir_a_indice(e, bl, meta)


def ir_a_rect(e, rect):
    bl = NAV.blancos()
    meta = next((i for i, b in enumerate(bl) if b['rect'] == rect), None)
    assert meta is not None, (rect, [b['rect'] for b in bl])
    ir_a_indice(e, bl, meta)


def ir_a_indice(e, bl, meta):
    cola, vistos = [(bl.index(NAV.enfocado()), [])], set()
    while cola:
        i, camino = cola.pop(0)
        if i == meta:
            for k in camino:
                tecla(e, k)
            break
        for k, (dx, dy) in NAV.FLECHAS.items():
            j = NAV.vecino(bl, bl[i]['rect'], dx, dy)
            if j is not None and j not in vistos:
                vistos.add(j)
                cola.append((j, camino + [k]))
    else:
        raise AssertionError(('no se llega con las flechas', bl[meta]['texto'], bl[meta]['rect']))
    tecla(e, pygame.K_RETURN)
    avanza(e, n=2)


def seguir(e):
    """Continuar: por el foco si la pantalla usa la navegación común; si no, con Enter."""
    if NAV.enfocado() is not None and any(b['texto'].upper().startswith('CONTINUAR') for b in NAV.blancos()):
        ir_a(e, 'CONTINUAR')
    else:
        tecla(e, pygame.K_RETURN); avanza(e, n=2)


CARRERA = {'datos_carrera': {'x': 1}, 'temporada': 3, 'jornada': 7, 'mi_equipo': 'MI CLUB', 'liga': 'MI LIGA',
           'slot_activo': 2}


def nuevo():
    NAV.reiniciar()
    e = {'current_screen': 'retos_screen', 'animaciones': True, **copy.deepcopy(CARRERA)}
    avanza(e, n=2)
    return e


def intacta(e):
    assert all(e.get(k) == v for k, v in CARRERA.items()), {k: e.get(k) for k in CARRERA}


def abrir_reto(e, rid):
    ir_a_rect(e, S.rect_tomo(S.ORDEN.index(rid)))
    assert e['retos']['vista'] == 'reto' and e['retos']['sel'] == rid, (rid, e['retos'].get('sel'))


# todas las páginas, con teclado, y Esc vuelve a la galería y luego al menú
e = nuevo()
foto('galeria')
for rid in S.ORDEN:
    abrir_reto(e, rid)
    foto(f'reto_{rid}')
    e['ayuda_abierta'] = True; avanza(e); e['ayuda_abierta'] = False
    tecla(e, pygame.K_ESCAPE); avanza(e)
    assert e['retos']['vista'] == 'galeria', rid
assert tecla(e, pygame.K_ESCAPE) == 'menu'
intacta(e)

# el final de los catorce, con lo que salga, sin caerse al menú
for rid in S.ORDEN:
    random.seed(23)
    e = nuevo()
    t = R.nueva_corrida(rid, CLUBES)
    if rid == 'mercado':
        R.poner_once(t, R.once_listo(R.oferta_de(t), random.Random(2)))
    while not R.terminado(t):
        R.simular_tanda(t) if rid == 'penales' else R.simular(t)
    S._terminar(e['retos'], t)
    avanza(e, ms=1500, n=4)
    assert e['current_screen'] == 'retos_screen' and e['retos']['vista'] == 'final', (rid, e['current_screen'])
    foto(f'fin_{rid}')
    ir_a(e, 'REINTENTAR')
    assert e['retos']['vista'] == 'reto', rid
    intacta(e)

# la tanda: se patea de verdad y se anota
e = nuevo()
abrir_reto(e, 'penales')
ir_a(e, 'PATEAR')
assert e['retos']['vista'] == 'tanda'
foto('tanda')
for _ in range(60):
    if e['retos']['vista'] != 'tanda':
        break
    tecla(e, pygame.K_a)
    avanza(e, ms=900, n=4)
    tecla(e, pygame.K_RETURN)
    avanza(e, ms=900, n=3)
assert e['retos']['vista'] in ('reto', 'final'), e['retos']['vista']
curso = e['retos']['datos']['curso'].get('penales')
assert (curso and len(curso['tandas']) == 1) or e['retos']['vista'] == 'final'
intacta(e)

# las medallas van dentro de la página del marcador, bajo «Continuar», sin pisar al protagonista ni salirse
from alpha_football.ui import penales_vivo as _PV
assert _PV.R_PIE_FINAL.x >= 540 + 90 and _PV.R_PIE_FINAL.right <= 1260 and _PV.R_PIE_FINAL.bottom <= 696
assert not _PV.R_PIE_FINAL.colliderect(_PV.R_CERRAR)

# el once de oferta: se arma, se juega simulado desde el prepartido y queda guardado
random.seed(5)
e = nuevo()
abrir_reto(e, 'mercado')
ir_a(e, 'ARMAR EL ONCE')
assert e['retos']['vista'] == 'mercado'
ir_a(e, 'ARMAR')
ir_a(e, 'LISTO')
# 'LISTO, A JUGAR' abre el partido de una vez, o deja en la página del reto con su botón de jugar
if e['current_screen'] == 'retos_screen':
    assert e['retos']['vista'] == 'reto'
    ir_a(e, 'SEGUIR' if any(b['texto'] == 'SEGUIR' for b in NAV.blancos()) else 'JUGAR')
assert e['current_screen'] == 'prepartido_screen' and e['reto_partido']
foto('prepartido')
tecla(e, pygame.K_2)
for _ in range(10):
    if e.get('reto_partido', {}).get('anotado'):
        break
    tecla(e, pygame.K_RETURN); avanza(e, ms=600)
assert e['reto_partido']['anotado']
assert 'mercado' in R.cargar()['curso']                       # guardado apenas termina
for _ in range(6):
    if e['current_screen'] != 'prepartido_screen':
        break
    seguir(e)
assert e['current_screen'] == 'retos_screen' and 'reto_partido' not in e
avanza(e, n=2)
intacta(e)


def en_vivo(rid):
    """Juega el partido del reto en vivo, de punta a punta, y vuelve a los retos."""
    random.seed(5)
    e = nuevo()
    abrir_reto(e, rid)
    ir_a(e, 'JUGAR')
    tecla(e, pygame.K_1)
    for _ in range(8):
        if e['current_screen'] == 'match_screen' and e.get('sim_resultado'):
            break
        tecla(e, pygame.K_RETURN); avanza(e, ms=600)
    avanza(e, ms=200, n=2)
    inicio = (e.get('sim_minuto'), e.get('sim_goles_l'), e.get('sim_goles_v'))
    foto(f'vivo_{rid}')
    e['sim_velocidad_factor'], e['sim_speed'] = 5, 40
    for _ in range(3000):
        cuadro(e, ms=120)
        if (e.get('sim_cambio_forzado') is not None or e.get('sim_estado') == 'medio_tiempo' or e.get('sim_charla')
                or e.get('sim_entrada') or e.get('sim_flash_goles')):
            tecla(e, pygame.K_RETURN)
        if e.get('sim_estado') != 'finalizado':
            continue
        if e.get('sim_tanda') or (e.get('sim_penales_sel') and not e.get('sim_penales_resuelto')):
            tecla(e, pygame.K_a if e.get('sim_tanda') else pygame.K_RETURN); avanza(e, ms=600, n=4)
            tecla(e, pygame.K_RETURN); avanza(e, ms=500)
        elif e.get('postpartido') is not None and e.get('sim_desarrollo_done'):
            break
    avanza(e, ms=400, n=4)
    assert e['reto_partido']['anotado'], rid
    foto(f'post_{rid}')
    for _ in range(6):
        if e['current_screen'] != 'match_screen':
            break
        seguir(e)
    assert e['current_screen'] == 'retos_screen' and 'reto_partido' not in e, (rid, e['current_screen'])
    avanza(e, ms=1500, n=4)
    intacta(e)
    assert e['retos']['vista'] == 'final'
    foto(f'final_{rid}')
    ir_a(e, 'VOLVER A LOS')
    assert e['retos']['vista'] == 'galeria'
    return inicio


assert en_vivo('minuto60') == (60, 0, 2)
assert en_vivo('nueve')[0] == 0

# después de jugar de todo y con el azar movido, la base de los retos vuelve a salir idéntica (reto del día igual para todos)
random.seed(987)
TS._cargar_clubes()
assert huella(cargar_base()) == BASE
print("OK test_retos")
