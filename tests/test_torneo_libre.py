# -*- coding: utf-8 -*-
"""Modo Torneo: formatos de 2 a 32 equipos, cada regla, guardar y cargar, y torneos jugados por las pantallas sin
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

from alpha_football import save, torneo_libre as TL, engine
save.guardar_en_slot = lambda *a, **k: None
TL.CARPETA = tempfile.mkdtemp()

import main as juego                                  # instala el get de eventos por cuadro
from alpha_football.ui import navegacion as NAV, atajos, ayuda, menu as M, torneo_libre_screen as S
from alpha_football.ui.menu import load_league_teams, _ligas_por_division
from alpha_football.models import alineacion_por_defecto
from alpha_football.partido_ctx import nuevo_estado

PANTALLAS = {n: importlib.import_module(r).render for n, r in juego.MODULOS_PANTALLA.items()}
CAPTURAS = os.environ.get('AF_CAPTURAS')

random.seed(7)
EQUIPOS = []
for _t in ('premier', 'laliga', 'brasil'):
    EQUIPOS += load_league_teams(_t).equipos
assert len(EQUIPOS) >= 32


def nuevo(formato, n, reglas=None, mio=0, seed=1):
    return TL.crear('Prueba', 'champions', formato, EQUIPOS[:n], reglas or {},
                    None if mio is None else EQUIPOS[mio].nombre, random.Random(seed))


def partidos(t, etapa=None):
    return [p for f in t['fechas'] if etapa in (None, f['etapa']) for p in f['partidos']]


def forzar(t, ref, gl, gv, pen=None, ctx=None):
    assert TL.anotar(t, ref, gl, gv, ctx, pen)


# ════════════════════════════════════════════════════════════ formatos

def test_formatos():
    for n in (2, 3, 5, 8, 20, 32):
        for formato in ('liga', 'eliminacion', 'grupos'):
            if formato == 'liga' and n > 20:
                try:
                    nuevo(formato, n)
                    raise AssertionError("la liga no admite más de 20")
                except ValueError:
                    continue
            t = nuevo(formato, n, {'tercero': True}, seed=n)
            TL.simular_todo(t)
            assert TL.terminado(t) and TL.campeon(t) in t['orden'], (formato, n)
            assert len(t['podio']) == len(set(t['podio'])) >= 2
            jugados = partidos(t)
            assert all(TL.jugado(p) and p['l'] != p['v'] for p in jugados)
            if formato == 'liga':
                assert len(jugados) == n * (n - 1) // 2
                assert all(x['pj'] == n - 1 for x in TL.tabla(t))
            elif formato == 'eliminacion':
                assert len(jugados) == (n - 1) + (1 if n >= 4 else 0), (n, len(jugados))      # + tercer puesto
            else:
                g = t['reglas']['grupos']
                assert sorted(map(len, t['grupos'])) == sorted(TL.tamanos_grupos(n, g))
                en_llaves = {c[x] for c in t['llaves'][0]['cruces'] for x in ('a', 'b') if c[x]}
                assert len(en_llaves) == g * t['reglas']['pasan']
                for k, grupo in enumerate(t['grupos']):
                    assert en_llaves >= {f['nombre'] for f in TL.tabla(t, k)[:t['reglas']['pasan']]}
            assert TL.goleadores(t) or all(p['gl'] + p['gv'] == 0 for p in jugados)
    print("  test_formatos (2, 3, 5, 8, 20 y 32): OK")


def test_descansan_los_mejores():
    for n in (3, 5, 20):
        t = nuevo('eliminacion', n)
        libres = [c['a'] for c in t['llaves'][0]['cruces'] if c['b'] is None]
        mejores = sorted(t['orden'], key=lambda x: -t['medias'][x])[:TL.descansan(n)]
        assert sorted(libres) == sorted(mejores), (n, libres, mejores)
    assert [TL.descansan(n) for n in (2, 3, 4, 5, 8, 9, 16, 17, 32)] == [0, 1, 0, 3, 0, 7, 0, 15, 0]
    print("  test_descansan_los_mejores: OK")


# ════════════════════════════════════════════════════════════ reglas

def test_ida_y_vuelta_y_final():
    assert len(partidos(nuevo('liga', 5, {'vueltas': 2}))) == 20
    for final_doble, vueltas, total in ((False, 1, 3), (True, 1, 4), (False, 2, 5), (True, 2, 6)):
        t = nuevo('eliminacion', 4, {'vueltas': vueltas, 'final_doble': final_doble})
        TL.simular_todo(t)
        assert len(partidos(t)) == total, (vueltas, final_doble, len(partidos(t)))
    print("  test_ida_y_vuelta_y_final: OK")


def test_tercer_puesto():
    for quiere in (True, False):
        t = nuevo('eliminacion', 8, {'tercero': quiere})
        TL.simular_todo(t)
        assert any(r.get('tercero') for r in t['llaves']) is quiere
        assert len(t['podio']) == (3 if quiere else 2)
        nombres = [f['nombre'] for f in t['fechas']]
        assert not quiere or nombres.index("Tercer puesto") == len(nombres) - 2
    print("  test_tercer_puesto: OK")


def _llave_2(visitante):
    """Semifinal a ida y vuelta: 1-0 en la ida y 2-1 en la vuelta (global 2-2; decide el gol de visitante)."""
    t = nuevo('eliminacion', 4, {'vueltas': 2, 'visitante': visitante})
    ida, vuelta = t['fechas'][0]['partidos'][0], t['fechas'][1]['partidos'][0]
    a, b = t['llaves'][0]['cruces'][0]['a'], t['llaves'][0]['cruces'][0]['b']
    assert (ida['l'], ida['v'], vuelta['l']) == (b, a, a)
    forzar(t, (0, 0), 1, 0)                     # b 1-0 a
    forzar(t, (0, 1), 1, 0)
    return t, a, b


def test_gol_de_visitante():
    t, a, b = _llave_2(True)
    p = t['fechas'][1]['partidos'][0]
    assert not TL.necesita_penales(t, p, 2, 1)  # global 2-2: b marcó uno de visitante y a ninguno, pasa b
    forzar(t, (1, 0), 2, 1)
    forzar(t, (1, 1), 3, 0)
    assert t['llaves'][0]['cruces'][0]['gana'] == b
    t, a, b = _llave_2(False)
    p = t['fechas'][1]['partidos'][0]
    assert TL.necesita_penales(t, p, 2, 1)
    try:
        TL.anotar(t, (1, 0), 2, 1)
        raise AssertionError("sin penales no se puede anotar")
    except ValueError:
        assert not TL.jugado(p)
    forzar(t, (1, 0), 2, 1, (4, 2))
    forzar(t, (1, 1), 3, 0)
    assert t['llaves'][0]['cruces'][0]['gana'] == a
    assert TL.anotar(t, (1, 0), 5, 0) is False and p['gl'] == 2      # una sola vez
    print("  test_gol_de_visitante y penales: OK")


def test_puntos():
    for puntos in (3, 2):
        t = nuevo('liga', 3, {'puntos': puntos})
        forzar(t, (0, 0), 1, 0)
        assert TL.tabla(t)[0]['pts'] == puntos
    print("  test_puntos: OK")


def test_cancha_neutral():
    for neutral, ventaja in ((True, 1.0), (False, engine.VENTAJA_LOCAL)):
        t = nuevo('liga', 2, {'neutral': neutral})
        antes, vistas = engine.VENTAJA_LOCAL, []
        original = engine._probs_ataque

        def mirar(*a, **k):
            vistas.append(engine.VENTAJA_LOCAL)
            return original(*a, **k)
        engine._probs_ataque = mirar
        try:
            TL.simular(t, (0, 0))
        finally:
            engine._probs_ataque = original
        assert vistas and set(vistas) == {ventaja} and engine.VENTAJA_LOCAL == antes
    print("  test_cancha_neutral: OK")


def test_sorteo():
    t = nuevo('eliminacion', 8, {'sorteo': 'cabezas'})
    orden = sorted(t['orden'], key=lambda x: -t['medias'][x])
    cruces = [{c['a'], c['b']} for c in t['llaves'][0]['cruces']]
    assert all({orden[i], orden[7 - i]} in cruces for i in range(4))
    t = nuevo('eliminacion', 8, {'sorteo': 'mano'})
    cruces = [{c['a'], c['b']} for c in t['llaves'][0]['cruces']]
    assert all({t['orden'][i], t['orden'][i + 1]} in cruces for i in range(0, 8, 2)), cruces
    t = nuevo('grupos', 8, {'sorteo': 'mano', 'grupos': 2})
    assert t['grupos'] == [t['orden'][:4], t['orden'][4:]]
    t = nuevo('grupos', 8, {'sorteo': 'cabezas', 'grupos': 4})
    cabezas = set(sorted(t['orden'], key=lambda x: -t['medias'][x])[:4])
    assert all(len(cabezas & set(g)) == 1 for g in t['grupos'])
    azar = {tuple(sorted(c['a'] for c in nuevo('eliminacion', 8, seed=s)['llaves'][0]['cruces'])) for s in range(8)}
    assert len(azar) > 1
    print("  test_sorteo (azar, cabezas de serie y a mano): OK")


def test_grupos_y_pasan():
    for g, pasan in ((2, 1), (2, 2), (4, 1), (8, 2)):
        t = nuevo('grupos', 32 if g == 8 else 8 if g == 2 else 16, {'grupos': g, 'pasan': pasan})
        assert (len(t['grupos']), t['reglas']['pasan']) == (g, pasan)
    for n in range(2, 33):
        for g in TL.opciones_grupos(n):
            assert TL.opciones_pasan(n, g)
            assert n < 4 or max(TL.tamanos_grupos(n, g)) <= TL.MAX_POR_GRUPO
    assert 'tercero' not in TL.reglas_visibles('liga', 8, {}) and 'puntos' not in TL.reglas_visibles('eliminacion', 8, {})
    assert 'visitante' not in TL.reglas_visibles('eliminacion', 8, {})
    assert 'visitante' in TL.reglas_visibles('eliminacion', 8, {'vueltas': 2})
    print("  test_grupos_y_pasan: OK")


def _con_incidencias(t, ref):
    """Un partido 1-0 en el que al local le sacan una roja a un titular, lesionan a otro y amonestan a un tercero."""
    p = TL.partido(t, ref)
    local, visita = TL.equipo(t, p['l']), TL.equipo(t, p['v'])
    once = lambda e: [e.jugadores[i] for i in e.alineacion_activa.titulares]
    ctx = nuevo_estado(local, visita, once(local), once(visita))
    ctx.fin = 90
    rojo, herido, amonestado = once(local)[5], once(local)[6], once(local)[7]
    ctx.incidencias = [{'tipo': 'sancion', 'jugador_id': id(rojo), 'partidos': 1},
                       {'tipo': 'lesion', 'jugador_id': id(herido), 'dias': 12}]
    ctx.amarillas = {id(amonestado): 1}
    assert TL.anotar(t, ref, 1, 0, ctx, None, (local, visita))
    return p['l'], rojo.id, herido.id, amonestado.id


def test_tarjetas_lesiones_cansancio():
    t = nuevo('liga', 2, {'vueltas': 2})
    club, rojo, herido, amonestado = _con_incidencias(t, (0, 0))
    de = {j.id: j for j in TL.equipo(t, club).jugadores}
    assert not de[rojo].disponible and de[rojo].partidos_sancion == 1
    assert not de[herido].disponible and de[herido].lesion_dias == 14
    assert de[amonestado].disponible and t['estado'][club][str(amonestado)]['amar'] == 1
    assert de[rojo].energia < 100
    e = TL.equipo(t, club)
    assert {e.jugadores[i].id for i in e.alineacion_activa.titulares}.isdisjoint({rojo, herido})
    TL.simular(t, (1, 0))                       # cumple la fecha: el expulsado vuelve
    assert {j.id: j for j in TL.equipo(t, club).jugadores}[rojo].partidos_sancion == 0

    t = nuevo('liga', 2, {'tarjetas': False, 'lesiones': False, 'cansancio': False, 'vueltas': 2})
    club, rojo, herido, amonestado = _con_incidencias(t, (0, 0))
    de = {j.id: j for j in TL.equipo(t, club).jugadores}
    assert de[rojo].disponible and de[herido].disponible and all(j.energia == 100 for j in de.values())
    assert not any(t['estado'].values())

    t = nuevo('liga', 3, {'vueltas': 2})        # tres amarillas en tres partidos = un partido fuera
    nombre = TL.partido(t, (0, 0))['l']
    jid = TL.equipo(t, nombre).jugadores[0].id
    t['estado'][nombre] = {str(jid): {'amar': 2}}
    local, visita = TL.equipo(t, nombre), TL.equipo(t, TL.partido(t, (0, 0))['v'])
    ctx = nuevo_estado(local, visita, local.jugadores[:11], visita.jugadores[:11])
    ctx.amarillas = {id(local.jugadores[0]): 1}
    TL.anotar(t, (0, 0), 0, 0, ctx, None, (local, visita))
    assert t['estado'][nombre][str(jid)].get('sanc') == 1 and not t['estado'][nombre][str(jid)].get('amar')
    print("  test_tarjetas_lesiones_cansancio: OK")


def test_todos_parejos():
    medias = lambda t: [TL.media_once(TL.Equipo.from_dict(d)) for d in t['equipos'].values()]
    normal = medias(nuevo('liga', 20))
    parejo = medias(nuevo('liga', 20, {'parejos': True}))
    assert max(normal) - min(normal) > 6 and max(parejo) - min(parejo) <= 2, (min(parejo), max(parejo))
    print("  test_todos_parejos: OK")


# ════════════════════════════════════════════════════════════ disco

def test_guardar_y_cargar():
    TL.CARPETA = tempfile.mkdtemp()
    t = nuevo('grupos', 8)
    TL.simular_fecha(t)
    assert TL.guardar(t)
    (item,) = TL.listar()
    leido = item['torneo']
    assert leido == json.loads(json.dumps(t))
    TL.simular_todo(leido)
    assert TL.guardar(leido) and TL.palmares()[0]['campeon'] == TL.campeon(leido)
    TL.simular_todo(leido)
    assert len(TL.palmares()) == 1
    for basura in ('{roto', '{"version": 1}', ''):
        with open(os.path.join(TL.CARPETA, 'torneo_malo.json'), 'w', encoding='utf-8') as f:
            f.write(basura)
        assert [x for x in TL.listar() if x['torneo'] is None]
    for x in TL.listar():
        TL.borrar(x['ruta'])
    assert not TL.listar() and TL.palmares()       # el palmarés no se pierde al borrar
    assert not [n for n in os.listdir(TL.CARPETA) if n.endswith('.tmp')]
    print("  test_guardar_y_cargar: OK")


# ════════════════════════════════════════════════════════════ por las pantallas

def cuadro(e, eventos=(), captura=None):
    """Un cuadro como el de main.py: navegación → pantalla → foco → barra de atajos."""
    nombre = e['current_screen']
    eventos = NAV.procesar(e, list(eventos), nombre)
    juego._cached_frame_events = eventos
    NAV.empezar()
    destino = PANTALLAS[nombre](screen, e)
    NAV.terminar(screen, e, nombre)
    if nombre not in atajos.SIN_BARRA:
        atajos.dibujar(screen, nombre, e)
    if captura and CAPTURAS:
        os.makedirs(CAPTURAS, exist_ok=True)
        pygame.image.save(screen, os.path.join(CAPTURAS, f"{captura}.png"))
    if destino:
        e['current_screen'] = destino
    return destino


def ver(e, captura=None):
    cuadro(e)
    return cuadro(e, captura=captura)


def clic(e, pos):
    return cuadro(e, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)])


def tecla(e, k, letra=''):
    return cuadro(e, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=letra, scancode=0)])


def pulsar(e, texto, n=0):
    """Clic en el n-ésimo botón (o fila) cuyo texto empieza por `texto`."""
    cuadro(e)
    hay = [b for b in NAV.blancos() if b['texto'].upper().startswith(texto.upper())]
    assert len(hay) > n, (texto, e['current_screen'], (e.get('tl') or {}).get('vista'), [b['texto'] for b in NAV.blancos()])
    return clic(e, hay[n]['rect'].center)


def carrera():
    random.seed(13)
    liga = load_league_teams('premier')
    mi = liga.equipos[0]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segunda = _ligas_por_division(liga, {}, {})
    return {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1, 'jornada': 1,
            'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras, 'segunda_division': segunda,
            'datos_carrera': {}, 'historial': [], 'transfer_log': [], 'copas': [], 'partido_actual': None,
            'current_screen': 'menu', 'menu_step': 'main', 'music_started': True, 'animaciones': False}


def foto(e):
    return json.dumps({'liga': e['liga'].to_dict(), 'mi': e['mi_equipo'].to_dict(), 'datos': e['datos_carrera'],
                       'alin': (e['alineacion_activa'].titulares, e['alineacion_activa'].formacion),
                       'ligas': {k: l.to_dict() for k, l in e['primera_division'].items()},
                       'n': (e['temporada'], e['jornada'], e['copas'], e['historial'], e['transfer_log'])},
                      sort_keys=True, default=str)


def intacta(e, antes, objetos):
    assert (e['liga'], e['mi_equipo'], e['alineacion_activa']) == objetos and e['liga'] is objetos[0]
    assert foto(e) == antes, "el torneo tocó la carrera"
    assert not any(k in e for k in ('torneo_libre', 'match_mode', 'amis_mio', 'amis_local', 'team_contexto'))


def jugar_en_vivo(e, captura=None):
    """Del primer cuadro del partido hasta salir de él; devuelve los penales pateados si los hubo."""
    for n in range(4000):
        if e['current_screen'] != 'match_screen':
            return
        e['sim_speed'] = 0
        if n == 30 and captura:
            cuadro(e, captura=captura + '_vivo')
        fin = e.get('sim_estado') == 'finalizado'
        if fin and e.get('sim_desarrollo_done'):
            cuadro(e, captura=captura and captura + '_final')
            tecla(e, pygame.K_RETURN)
        elif fin and e.get('sim_tanda'):
            tecla(e, pygame.K_RETURN)
        elif fin and e.get('sim_penales_sel') is not None:
            from alpha_football.ui import match_screen as MS
            clic(e, MS.R_PENALES_DEFINIR.center)
            if not e.get('sim_tanda'):
                for i in range(5):
                    tecla(e, pygame.K_1 + i)
                tecla(e, pygame.K_RETURN)
        else:
            tecla(e, pygame.K_RETURN)
    raise AssertionError(f"el partido no termina: {e.get('sim_estado')} min {e.get('sim_minuto')}")


def test_no_suma_trofeos_a_la_carrera():
    from alpha_football import album, logros, momentos
    e = carrera()
    todo = lambda: json.dumps([e['datos_carrera'], logros.logros(e), momentos.lista(e)], sort_keys=True, default=str)
    antes = todo()
    rival = next(q for q in e['liga'].equipos if q is not e['mi_equipo'])
    e['torneo_libre'] = {'t': {}, 'ref': (0, 0)}
    assert logros.registrar_partido(e, e['mi_equipo'], rival, 5, 0, 'copa') == [] and todo() == antes
    del e['torneo_libre']
    assert logros.registrar_partido(e, e['mi_equipo'], rival, 5, 0, 'copa') is not None and todo() != antes
    assert not {'torneo_libre', 'copa_alpha'} & set(getattr(album, 'NOMBRE_TITULO', {}))


def test_torneo_completo_por_pantallas():
    TL.CARPETA = tempfile.mkdtemp()
    random.seed(5)
    e = carrera()
    antes, objetos = foto(e), (e['liga'], e['mi_equipo'], e['alineacion_activa'])
    ver(e, '01_menu')
    assert any(o[2] == 'torneo' for o in M.inicio.opciones([]))
    pulsar_menu = [o[2] for o in e['_inicio']['opciones']].index('torneo')
    clic(e, M.inicio.rect_opcion(pulsar_menu).center)
    assert e['current_screen'] == 'torneo_libre_screen'
    ver(e, '02_lista_vacia')
    pulsar(e, "CREAR TORNEO")
    assert e['tl']['vista'] == 'nombre'
    for letra in "Copa Ñandú":
        tecla(e, pygame.K_SPACE if letra == ' ' else pygame.K_a, letra)
    assert e['tl']['nombre'] == "Copa Ñandú", e['tl']['nombre']
    ver(e, '03_nombre')
    pulsar(e, "La Mundial")
    pulsar(e, "CONTINUAR")
    pulsar(e, "4")
    ver(e, '04_formato')
    pulsar(e, "CONTINUAR")
    ver(e, '05_equipos_vacio')
    for k in range(3):
        nombre = S._origen(e['tl'])[k]
        pulsar(e, nombre)
    mio = e['tl']['elegidos'][0]
    pulsar(e, mio, 1)                                    # el de la lista de la derecha: lo manejo
    assert e['tl']['mio'] == mio
    for letra in "milan":
        tecla(e, pygame.K_m, letra)
    ver(e, '06_equipos_buscando')
    assert S._origen(e['tl'])
    pulsar(e, S._origen(e['tl'])[0])
    assert len(e['tl']['elegidos']) == 4
    ver(e, '07_equipos_completos')
    pulsar(e, "CONTINUAR")
    ver(e, '08_reglas')
    tecla(e, pygame.K_ESCAPE)                            # volver no pierde lo elegido
    assert e['tl']['vista'] == 'equipos' and len(e['tl']['elegidos']) == 4 and e['tl']['mio'] == mio
    pulsar(e, "CONTINUAR")
    pulsar(e, "A mano")
    pulsar(e, "Sí", 0)                                   # tercer puesto
    pulsar(e, "CONTINUAR")
    ver(e, '09_sorteo')
    orden = list(e['tl']['orden'])
    pulsar(e, orden[0])
    pulsar(e, orden[2])
    assert e['tl']['orden'][0] == orden[2] and e['tl']['orden'][2] == orden[0]
    pulsar(e, "EMPEZAR")
    t = e['tl']['t']
    assert e['tl']['vista'] == 'torneo' and t['mio'] == mio and t['reglas']['tercero'] and t['nombre'] == "Copa Ñandú"
    assert len(TL.listar()) == 1
    ver(e, '10_torneo_cuadro')

    # 1. mi semifinal: dirección de equipo, rival y simular al instante desde el prepartido
    pulsar(e, "JUGAR")
    assert e['current_screen'] == 'prepartido_screen' and e['mi_equipo'] is None and e['amis_mio'].nombre == mio
    ver(e, '11_prepartido')
    tecla(e, pygame.K_3)
    assert e['current_screen'] == 'team_screen'
    ver(e, '12_direccion')
    antes_form = e['amis_mio'].alineacion_activa.formacion
    tecla(e, pygame.K_RIGHTBRACKET, ']')
    tecla(e, pygame.K_RETURN)
    for _ in range(3):
        if e['current_screen'] == 'team_screen':
            tecla(e, pygame.K_RETURN)
    assert e['current_screen'] == 'prepartido_screen', e['current_screen']
    formacion = e['amis_mio'].alineacion_activa.formacion
    assert formacion != antes_form
    tecla(e, pygame.K_4)
    assert e['current_screen'] == 'team_screen' and e['team_equipo_objetivo'].nombre != mio
    tecla(e, pygame.K_ESCAPE)
    e['current_screen'] = 'prepartido_screen'
    e.pop('team_equipo_objetivo', None)
    tecla(e, pygame.K_2)
    ver(e, '13_resultado')
    ref_mio = e['torneo_libre']['ref']
    assert TL.jugado(TL.partido(t, ref_mio))
    marcador = (TL.partido(t, ref_mio)['gl'], TL.partido(t, ref_mio)['gv'])
    for n in range(6):
        if e['current_screen'] == 'prepartido_screen':
            tecla(e, pygame.K_RETURN)
    assert e['current_screen'] == 'torneo_libre_screen'
    intacta(e, antes, objetos)
    assert (TL.partido(t, ref_mio)['gl'], TL.partido(t, ref_mio)['gv']) == marcador
    assert t['once'][mio]['formacion'] == formacion            # la alineación se conserva
    assert all(TL.jugado(p) for p in t['fechas'][0]['partidos'])
    leido = TL.listar()[0]['torneo']
    assert TL.jugado(TL.partido(leido, ref_mio)) and leido['once'][mio]['formacion'] == formacion
    ver(e, '14_tras_mi_partido')

    # 2. el siguiente, en vivo (mío o mirando)
    ref = TL.proximo(t)
    juego_yo = mio in (TL.partido(t, ref)['l'], TL.partido(t, ref)['v'])
    pulsar(e, "JUGAR" if juego_yo else "VER EN VIVO")
    if juego_yo:
        assert e['amis_mio'].alineacion_activa.formacion == formacion
        tecla(e, pygame.K_1)
    jugar_en_vivo(e, '15_partido')
    assert e['current_screen'] == 'torneo_libre_screen', e['current_screen']
    assert TL.jugado(TL.partido(t, ref))
    intacta(e, antes, objetos)

    # 3. lo que falta, con los botones de simular
    for texto in ("Resultados", "Goleadores"):
        pulsar(e, texto)
        ver(e, f'16_{texto.lower()}')
    pulsar(e, "Simular hasta el final")
    assert TL.terminado(t) and e['tl']['tab'] == 'campeon'
    ver(e, '17_campeon')
    pulsar(e, "Ver el palmarés")
    ver(e, '18_palmares')
    tecla(e, pygame.K_ESCAPE)
    tecla(e, pygame.K_ESCAPE)
    assert e['tl']['vista'] == 'lista'
    ver(e, '19_lista')
    pulsar(e, "Borrar")
    ver(e, '20_borrar')
    pulsar(e, "Sí, borrar")
    cuadro(e)
    assert not TL.listar() and TL.palmares()
    tecla(e, pygame.K_ESCAPE)
    assert e['current_screen'] == 'menu' and e['menu_step'] == 'main'
    intacta(e, antes, objetos)
    print("  test_torneo_completo_por_pantallas: OK")


def test_empate_en_vivo_con_penales():
    """Final 0-0 (motor sin goles): los penales se juegan como en copa; y mirando se resuelven solos."""
    TL.CARPETA = tempfile.mkdtemp()
    from alpha_football.ui import match_screen as MS
    original = engine.simular_rango

    def sin_goles(*a, **k):
        _l, _v, ev = original(*a, **k)
        ev[:] = [x for x in ev if x['tipo'] != 'gol']
        return 0, 0, ev
    engine.simular_rango = sin_goles
    try:
        for mio in (1, 0, None):
            random.seed(3)
            e = carrera()
            antes, objetos = foto(e), (e['liga'], e['mi_equipo'], e['alineacion_activa'])
            t = nuevo('eliminacion', 2, mio=mio, seed=2)
            e.update(current_screen='torneo_libre_screen', tl={})
            S._abrir_torneo(e['tl'], t)
            pulsar(e, "VER EN VIVO" if mio is None else "JUGAR")
            if mio is not None:
                assert e['current_screen'] == 'prepartido_screen'
                tecla(e, pygame.K_1)
            vio_penales = False
            for n in range(4000):
                if e['current_screen'] != 'match_screen':
                    break
                if e.get('sim_penales_sel') is not None or e.get('sim_tanda'):
                    vio_penales = True
                jugar = e.get('sim_estado') == 'finalizado' and e.get('sim_desarrollo_done')
                e['sim_speed'] = 0
                if jugar:
                    cuadro(e, captura=f'21_penales_final_{mio}')
                if e.get('sim_penales_sel') is not None and not e.get('sim_tanda') and not e.get('sim_penales_resuelto'):
                    for k in range(5):
                        tecla(e, pygame.K_RETURN)
                        tecla(e, pygame.K_DOWN)
                    clic(e, MS.R_PENALES_DEFINIR.center)
                else:
                    tecla(e, pygame.K_RETURN)
            assert e['current_screen'] == 'torneo_libre_screen', (mio, e['current_screen'], e.get('sim_estado'))
            p = t['fechas'][0]['partidos'][0]
            assert (p['gl'], p['gv']) == (0, 0) and p['pen'] and p['pen'][0] != p['pen'][1]
            assert vio_penales is (mio is not None), (mio, vio_penales)
            assert TL.campeon(t) == (p['l'] if p['pen'][0] > p['pen'][1] else p['v'])
            intacta(e, antes, objetos)
    finally:
        engine.simular_rango = original
    print("  test_empate_en_vivo_con_penales: OK")


def test_tactica_y_rival_en_vivo_de_visitante():
    TL.CARPETA = tempfile.mkdtemp()
    random.seed(4)
    e = carrera()
    antes, objetos = foto(e), (e['liga'], e['mi_equipo'], e['alineacion_activa'])
    t = nuevo('liga', 2, mio=1, seed=4)
    if TL.partido(t, TL.proximo(t))['v'] != t['mio']:
        t['mio'] = TL.partido(t, TL.proximo(t))['v']
    e.update(current_screen='torneo_libre_screen', tl={})
    S._abrir_torneo(e['tl'], t)
    pulsar(e, "JUGAR")
    assert e['amis_mio'] is e['amis_visitante']
    tecla(e, pygame.K_1)
    for _ in range(40):
        if e.get('sim_estado') == 'jugando' and not e.get('sim_flash_goles'):
            break
        e['sim_speed'] = 0
        tecla(e, pygame.K_RETURN)
    assert e['sim_estado'] == 'jugando', e['sim_estado']
    antes_form = e['amis_mio'].alineacion_activa.formacion
    tecla(e, pygame.K_t)
    assert e.get('sim_tactico_abierto')
    tecla(e, pygame.K_RIGHTBRACKET, ']')
    ver(e, '22_vivo_tactica')
    tecla(e, pygame.K_RETURN)
    assert not e.get('sim_tactico_abierto')
    formacion = e['amis_mio'].alineacion_activa.formacion
    assert formacion != antes_form
    tecla(e, pygame.K_r)
    assert e.get('sim_rival_abierto')
    ver(e, '23_vivo_rival')
    tecla(e, pygame.K_ESCAPE)
    assert not e.get('sim_rival_abierto') and e['current_screen'] == 'match_screen'
    jugar_en_vivo(e)
    assert e['current_screen'] == 'torneo_libre_screen' and TL.jugado(t['fechas'][0]['partidos'][0])
    assert t['once'][t['mio']]['formacion']
    intacta(e, antes, objetos)
    print("  test_tactica_y_rival_en_vivo_de_visitante: OK")


def test_cerrar_a_mitad_de_partido():
    TL.CARPETA = tempfile.mkdtemp()
    e = carrera()
    antes, objetos = foto(e), (e['liga'], e['mi_equipo'], e['alineacion_activa'])
    t = nuevo('liga', 4)
    S.jugar_partido(e, t, TL.proximo(t))
    assert e['mi_equipo'] is None
    e.update(current_screen='menu', menu_step='main')
    ver(e)
    intacta(e, antes, objetos)
    assert not TL.jugado(TL.partido(t, TL.proximo(t)))
    print("  test_cerrar_a_mitad_de_partido: OK")


def test_pantallas_llenas():
    """32 equipos y nombres largos: se dibuja todo y cada vista tiene ayuda."""
    TL.CARPETA = tempfile.mkdtemp()
    e = {'current_screen': 'torneo_libre_screen', 'menu_step': 'main', 'animaciones': False}
    ver(e)
    e['tl'].update(S._borrador(), vista='equipos', n=32, formato='grupos')
    ver(e)
    ui = e['tl']
    largos = sorted(ui['clubes'], key=lambda n: -len(n))
    ui['elegidos'] = largos[:32]
    ui['mio'] = largos[0]
    ver(e, '30_equipos_32')
    assert ayuda.items('torneo_libre_screen', e)
    ui['reglas'].update(sorteo='mano', vueltas=2, grupos=8, final_doble=True, tercero=True)
    ui['vista'] = 'reglas'
    ver(e, '31_reglas_grupos')
    assert ayuda.items('torneo_libre_screen', e)
    pulsar(e, "CONTINUAR")
    ver(e, '32_sorteo_grupos')
    pulsar(e, "EMPEZAR")
    t = e['tl']['t']
    ver(e, '33_grupos_32')
    pulsar(e, "Cuadro")
    ver(e, '34_cuadro_sin_grupos')
    TL.simular_fecha(t)
    pulsar(e, "Resultados")
    ver(e, '35_resultados_32')
    while not t['llaves']:
        TL.simular_fecha(t)
    pulsar(e, "Grupos")
    pulsar(e, "Más grupos")
    ver(e, '36_grupos_pagina2')
    pulsar(e, "Cuadro")
    ver(e, '37_cuadro_16_grupos')
    TL.simular_todo(t)
    ver(e, '38_cuadro_lleno')
    assert ayuda.items('torneo_libre_screen', e)

    for formato, n, nombre in (('eliminacion', 32, '39_cuadro_32'), ('eliminacion', 21, '40_cuadro_21'),
                               ('eliminacion', 5, '41_cuadro_5'), ('liga', 20, '42_liga_20'), ('grupos', 5, '43_grupos_5')):
        t = TL.crear('Un nombre de torneo de lo más largo!', 'liga', formato, [ui['clubes'][x][0] for x in largos[:n]],
                     {'tercero': True, 'vueltas': 2, 'final_doble': True}, largos[0])
        S._abrir_torneo(ui, t)
        TL.simular_fecha(t)
        ver(e, nombre)
        TL.simular_todo(t)
        ui['tab'] = 'tabla' if formato == 'liga' else 'cuadro'
        ver(e, nombre + '_fin')
    ui.update(vista='sorteo', formato='eliminacion', elegidos=largos[:32], orden=list(largos[:32]), marcado=3, n=32)
    ver(e, '44_sorteo_32')
    ui.update(elegidos=largos[:21], orden=largos[TL.descansan(21):21], n=21)
    ui['orden'] = [n for n in largos[:21] if n not in S._descansan_en_sorteo(ui)]
    ver(e, '45_sorteo_21')
    with open(os.path.join(TL.CARPETA, 'torneo_malo.json'), 'w', encoding='utf-8') as f:
        f.write('{roto')
    ui.update(vista='lista', lista=None)
    ver(e, '46_lista_llena')
    print("  test_pantallas_llenas: OK")


if __name__ == '__main__':
    for nombre_prueba, prueba in list(globals().items()):
        if nombre_prueba.startswith('test_') and callable(prueba):
            prueba()
    print("OK: modo torneo")
