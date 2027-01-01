# -*- coding: utf-8 -*-
"""Teclado y control: en cada pantalla de MODULOS_PANTALLA el foco arranca en un botón, con las flechas se
llega a todos, A/Enter pulsa la acción principal y B/Esc vuelve. Recorre el mismo camino que main.py."""
import sys, os, random, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import importlib
import logging
logging.disable(logging.WARNING)
import pygame; pygame.init()
random.seed(13)
screen = pygame.display.set_mode((1280, 720))

_tmp = tempfile.mkdtemp()
from alpha_football import save, torneo_libre
torneo_libre.CARPETA = _tmp + '/torneos'
save.guardar_en_slot = lambda *a, **k: None          # los tests no tocan los slots reales
os.chdir(_tmp)

import main as juego                                  # instala el get de eventos por cuadro
from alpha_football.ui import navegacion as NAV
from alpha_football.models import alineacion_por_defecto
from alpha_football.ui.menu import load_league_teams, _ligas_por_division

PANTALLAS = {n: importlib.import_module(r).render for n, r in juego.MODULOS_PANTALLA.items()}


def carrera(**extra):
    random.seed(13)
    liga = load_league_teams('premier')
    mi = liga.equipos[0]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segunda = _ligas_por_division(liga, {}, {})
    e = {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
         'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras,
         'segunda_division': segunda, 'datos_carrera': {}, 'historial': [], 'transfer_log': [], 'copas': []}
    e.update(extra)
    return e


def cuadro(e, eventos=()):
    """Un cuadro como el de main.py: navegación → pantalla → foco."""
    nombre = e['current_screen']
    eventos = NAV.procesar(e, list(eventos), nombre)
    juego._cached_frame_events = eventos
    NAV.empezar()
    destino = PANTALLAS[nombre](screen, e)
    NAV.terminar(screen, e, nombre)
    return destino


def tecla(k, mando=None):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0, mando=mando)


ABIERTAS = set()


def abrir(nombre, e):
    ABIERTAS.add(nombre)
    NAV.reiniciar()
    e['current_screen'] = nombre
    for _ in range(2):
        d = cuadro(e)
        assert d in (None, nombre), (nombre, 'se sale sola', d)
    return e


def alcanzables(blancos):
    """Índices a los que se llega con las cuatro flechas desde la acción principal."""
    vistos, cola = set(), [NAV._principal(blancos)]
    while cola:
        i = cola.pop()
        if i in vistos:
            continue
        vistos.add(i)
        for dx, dy in NAV.FLECHAS.values():
            j = NAV.vecino(blancos, blancos[i]['rect'], dx, dy)
            if j is not None:
                cola.append(j)
    return vistos


def revisar(nombre, e):
    """Devuelve (botones, inalcanzables, foco inicial) de una pantalla con navegación por dirección."""
    abrir(nombre, e)
    if NAV._vista['propio']:
        return None
    bl = NAV.blancos()
    assert bl, (nombre, 'sin botones')
    assert NAV.enfocado() is not None, (nombre, 'sin foco')
    faltan = [(b['texto'], tuple(b['rect'])) for i, b in enumerate(bl) if i not in alcanzables(bl)]
    return len(bl), faltan, NAV.enfocado()


def enter(e, pad=None):
    """A del control (o Enter): el clic sale y la pantalla lo atiende en el mismo cuadro."""
    return cuadro(e, [tecla(pygame.K_RETURN, pad or 'A')])


def esc(e):
    return cuadro(e, [tecla(pygame.K_ESCAPE, 'B')])


def ir_a(e, texto):
    """Lleva el foco, solo con flechas, al primer botón cuyo texto empieza por `texto`."""
    bl = NAV.blancos()
    meta = next(i for i, b in enumerate(bl) if b['texto'].upper().startswith(texto))
    cola = [(bl.index(NAV.enfocado()), [])]
    vistos = set()
    while cola:
        i, camino = cola.pop(0)
        if i == meta:
            break
        for k, (dx, dy) in NAV.FLECHAS.items():
            j = NAV.vecino(bl, bl[i]['rect'], dx, dy)
            if j is not None and j not in vistos:
                vistos.add(j)
                cola.append((j, camino + [k]))
    else:
        raise AssertionError(f'no se llega a {texto}')
    for k in camino:
        cuadro(e, [tecla(k)])
    assert NAV.enfocado()['texto'].upper().startswith(texto), (texto, NAV.enfocado())


def con_ofertas():
    e = carrera()
    club = e['liga'].equipos[4]
    e['ofertas_recibidas'] = [{'jugador': j, 'comprador': club, 'monto': 5_000_000, 'jornadas': 3}
                              for j in e['mi_equipo'].jugadores[:5]]
    return e


def con_partido():
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    e = carrera()
    liga, mi = e['liga'], e['mi_equipo']
    if not getattr(liga, 'calendario', None):
        inicializar_calendario_liga(liga)
    e['partido_actual'] = next(p for p in liga.calendario if p.jornada == liga.jornada_actual
                               and mi.id in (p.local_id, p.visitante_id))
    e['match_mode'] = 'liga'
    return e


def con_chats():
    from alpha_football import correo as C
    e = carrera()
    for j in e['mi_equipo'].jugadores[:6]:
        C.enviar(e, 'jugador', "Una pregunta", "Míster, ¿mañana hay doble turno?", jugador=j)
    return e


def con_correo():
    from alpha_football import correo as C
    e = carrera()
    for i in range(14):
        C.enviar(e, 'club', f'Asunto {i}', 'Cuerpo del mensaje')
    return e


def con_favoritos():
    from alpha_football import negociacion as N
    e = carrera()
    for j in e['liga'].equipos[5].jugadores[:14]:
        N.alternar_favorito(e, j)
    return e


def con_negociacion():
    from alpha_football import negociacion as N
    e = carrera()
    otro = e['liga'].equipos[5]
    N.iniciar_negociacion(e, otro.jugadores[3], otro, 'fichaje', 'league_screen')
    return e


def probar_direccion(nombre, e, principal):
    """Pantalla con navegación por dirección: foco en la acción principal y a todo se llega."""
    n, faltan, foco = revisar(nombre, e)
    assert not faltan, (nombre, 'sin llegar', faltan)
    if principal:
        assert foco['texto'].upper().startswith(principal), (nombre, 'foco inicial', foco)
    return n


HUB = 'league_screen'


def en_hub():
    e = carrera()
    e['datos_carrera']['aviso_mercado_visto'] = [1, '2026-07-01']    # sin el cartel del mercado
    return e


def test_direccion_por_pantalla():
    # nombre: (estado, texto de la acción principal, destino de B/Esc)
    casos = {
        'plantilla_screen': (carrera(), None, HUB),
        'cantera_screen': (carrera(), 'SUBIR', HUB),
        'calendario_screen': (carrera(), None, HUB),
        'buscador_screen': (carrera(), 'BUSCAR', HUB),
        'favoritos_screen': (con_favoritos(), None, HUB),
        'mira_screen': (dict(con_ofertas(), mira_sec='todo'), None, HUB),
        'historial_pases_screen': (carrera(), None, HUB),
        'notificaciones_screen': (con_correo(), None, HUB),
        'finanzas_screen': (carrera(), None, HUB),
        'patrocinios_screen': (carrera(), None, HUB),
        'ofertas_screen': (con_ofertas(), 'ACEPTAR', HUB),
        'correo_screen': (con_correo(), None, 'notificaciones_screen'),
        'chat_screen': (con_chats(), None, 'notificaciones_screen'),
        'team_screen': (carrera(), 'CONFIRMAR', None),
        'edit_screen': ({'menu_step': 'main'}, None, 'menu'),
        'torneo_libre_screen': ({'menu_step': 'main'}, 'CREAR', 'menu'),
        'retos_screen': ({'menu_step': 'main'}, None, 'menu'),
        'save_slots_screen': (carrera(save_slots_return=HUB), None, HUB),
        'tecnico_screen': (carrera(), None, HUB),
        'economia_screen': (carrera(), None, HUB),
        'rivales_screen': (carrera(), None, 'career_screen'),
    }
    for nombre, (e, principal, vuelta) in casos.items():
        n = probar_direccion(nombre, e, principal)
        abrir(nombre, e)
        destino = esc(e)
        if vuelta:
            assert destino == vuelta, (nombre, 'B no vuelve', destino)
        print(f"  {nombre}: {n} botones, todos alcanzables, B vuelve: OK")


def test_correo_y_plantilla_la_lista_se_desplaza():
    e = abrir('correo_screen', con_correo())
    for _ in range(13):
        cuadro(e, [tecla(pygame.K_DOWN)])
    assert e['correo_sel'] == 13 and NAV.enfocado()['sel'], (e['correo_sel'], NAV.enfocado())
    e = abrir('plantilla_screen', carrera())
    for _ in range(len(e['mi_equipo'].jugadores) - 1):
        cuadro(e, [tecla(pygame.K_DOWN)])
    assert NAV.enfocado()['fila'] == 'plantilla' and NAV.enfocado()['sel'] and e['plantilla_scroll'] > 0
    # ← → salen de la lista a los botones
    cuadro(e, [tecla(pygame.K_RIGHT)])
    assert not NAV.enfocado().get('fila'), NAV.enfocado()
    print("  test_correo_y_plantilla_la_lista_se_desplaza: OK")


def test_correo_enter_abre_y_decide():
    from alpha_football import correo as C
    from alpha_football.ui import correo_screen as CS, notificaciones_screen as NS
    e = con_correo()
    e['datos_carrera']['correo'] = []
    ev = {'opciones': ['UNO', 'DOS', 'TRES'], 'resuelto': None, 'id': 'x', 'defecto': 0, 'protagonistas': []}
    C.enviar(e, 'club', 'Decide', 'x')['evento'] = ev
    destinos = ['plantilla_screen', 'team_screen', 'finanzas_screen', 'objetivos_screen', 'negociaciones', 'cantera_screen',
                'calendario_screen', 'ofertas_screen', 'historial_pases_screen', 'patrocinios_screen', 'career_screen',
                'ofertas_dt_screen', 'contrato_dt_screen', 'buscador_screen']
    for d in destinos:
        C.enviar(e, 'club', d, 'x', C.accion(d, 'IR'))
    lista = C.de_canal(e, 'correo')
    for i, m in enumerate(lista[:-1]):
        for der in (False, True):                        # Enter desde la lista y desde el botón rojo
            NAV.reiniciar()
            e['current_screen'] = NS.abrir(e, 'correo', m)
            cuadro(e); cuadro(e)
            assert NAV.enfocado()['fila'] == 'correo' and NAV.enfocado()['sel'] and e['correo_sel'] == i
            if der:
                cuadro(e, [tecla(pygame.K_RIGHT)]); cuadro(e)
                assert NAV.enfocado()['rect'] == CS._rect_accion(), (m['asunto'], NAV.enfocado())
            destino = enter(e)
            assert destino == {'negociaciones': HUB}.get(m['asunto'], m['asunto']), (m['asunto'], der, destino)
            nuevo = C.enviar(e, 'club', 'Llegó otro', 'x')           # al volver, el mismo mensaje
            e['current_screen'] = C.retorno(e, destino, HUB)
            assert e['current_screen'] == 'correo_screen'
            cuadro(e); cuadro(e)
            assert C.de_canal(e, 'correo')[e['correo_sel']] is m and NAV.enfocado()['sel']
            C.borrar(e, nuevo['id'])
    from alpha_football import eventos as EV
    decidido, original = [], EV.resolver
    EV.resolver = lambda est, mid, o: decidido.append(o)
    try:
        for pasos, sale in (((), 0), ((pygame.K_RIGHT,), 0), ((pygame.K_RIGHT, pygame.K_DOWN), 1),
                            ((pygame.K_RIGHT, pygame.K_DOWN, pygame.K_DOWN), 2),
                            ((pygame.K_RIGHT, pygame.K_DOWN, pygame.K_UP), 0)):
            NAV.reiniciar(); e['correo_opc'] = 0
            e['current_screen'] = NS.abrir(e, 'correo', lista[-1])
            cuadro(e); cuadro(e)
            for k in pasos:
                cuadro(e, [tecla(k)]); cuadro(e)
            assert C.de_canal(e, 'correo')[e['correo_sel']] is lista[-1], pasos
            enter(e)
            assert decidido[-1] == sale, (pasos, decidido[-1])
    finally:
        EV.resolver = original
    print("  test_correo_enter_abre_y_decide: OK")


def test_acciones_principales():
    e = abrir('cantera_screen', carrera())
    e['datos_carrera'].setdefault('cantera', [])
    from alpha_football import cantera as K
    if K.cantera(e):
        n = len(K.cantera(e)); enter(e); assert len(K.cantera(e)) == n - 1
    e = abrir('plantilla_screen', carrera())
    ir_a(e, 'LIBERAR'); enter(e)
    assert e.get('plantilla_liberar_sel') is not None
    cuadro(e)                                            # el diálogo captura el foco
    assert NAV.enfocado()['texto'].startswith('CONFIRMAR') and len(NAV.blancos()) == 2
    esc(e); cuadro(e)
    assert e.get('plantilla_liberar_sel') is None and len(NAV.blancos()) > 2
    e = abrir('buscador_screen', carrera())
    enter(e); assert e['busq']['buscado'] if 'busq' in e else True
    ir_a(e, 'FILTROS'); enter(e); cuadro(e)
    assert e['filtros_abierto'] and NAV.enfocado()['texto'].startswith('APLICAR')
    esc(e); assert not e.get('filtros_abierto')
    e = abrir('save_slots_screen', carrera(save_slots_return=HUB))
    cuadro(e, [tecla(pygame.K_DOWN)]); assert e['slot_foco'] == 1
    ir_a(e, 'SALIR AL MENÚ'); assert enter(e) == 'menu'
    e = abrir('notificaciones_screen', con_correo())
    assert enter(e) == 'correo_screen'
    e = abrir('team_screen', carrera())
    assert enter(e) not in (None, 'team_screen')
    print("  test_acciones_principales: OK")


def test_dialogo_salir_del_hub():
    e = abrir(HUB, en_hub())
    esc(e); cuadro(e)
    assert e['dialogo_salir'] and NAV.enfocado()['texto'] == 'GUARDAR Y SALIR'
    cuadro(e, [tecla(pygame.K_RIGHT)])
    assert NAV.enfocado()['texto'] == 'SALIR SIN GUARDAR'
    esc(e); cuadro(e)
    assert not e['dialogo_salir'] and len(NAV.blancos()) > 3
    esc(e); cuadro(e); cuadro(e, [tecla(pygame.K_RIGHT)])
    assert enter(e) == 'menu'
    print("  test_dialogo_salir_del_hub: OK")


def test_inicio_sin_mouse():
    """Inicio: a todo lo que tiene clic se llega con flechas, en cada pestaña y con cada panel."""
    from alpha_football.ui import league_screen as L
    for tab in L.PESTANAS:
        for panel in (('noticias', 'liga', 'copa') if tab == 'inicio' else ('noticias',)):
            e = en_hub(); e['hub_tab'], e['hub_tabla_tab'] = tab, panel
            probar_direccion(HUB, e, None)
    e = abrir(HUB, en_hub())
    assert NAV.enfocado()['rect'] == L.R_JUGAR, NAV.enfocado()
    ir_a(e, 'COPA'); enter(e); assert e['hub_tabla_tab'] == 'copa'
    cuadro(e, [tecla(pygame.K_TAB)]); assert e['hub_tab'] == L.PESTANAS[1]
    cuadro(e); cuadro(e, [tecla(pygame.K_UNKNOWN, 'RB')]); assert e['hub_tab'] == L.PESTANAS[2]
    e = abrir(HUB, en_hub()); ir_a(e, 'CORREO'); assert enter(e) == 'notificaciones_screen'

    e = en_hub(); e['hub_tabla_tab'] = 'copa'          # sin copa continental: VER COPA
    orig = L._sin_copa_continental
    L._sin_copa_continental = lambda est: True
    try:
        abrir(HUB, e); ir_a(e, 'VER COPA'); assert enter(e) == 'otras_ligas_screen'
    finally:
        L._sin_copa_continental = orig

    e = en_hub(); feed = [{'id': i} for i in range(6)]    # noticias del panel
    from alpha_football.ui import noticias_visual as V, noticias_screen as NS
    orig = (L.feed_actual, V.tarjeta, NS.abrir)
    L.feed_actual = lambda est, ahora: (feed, 0)
    V.tarjeta = lambda n, w, h: pygame.Surface((w, h))
    NS.abrir = lambda est, i: ('noticias_screen', i)[0]
    try:
        abrir(HUB, e); ir_a(e, 'NOTICIA')
        while NAV.enfocado()['texto'] != 'NOTICIA':
            cuadro(e, [tecla(pygame.K_DOWN)])
        assert enter(e) == 'noticias_screen'
    finally:
        L.feed_actual, V.tarjeta, NS.abrir = orig
    print("  test_inicio_sin_mouse: OK")


def test_opciones_sin_mouse():
    from alpha_football import audio
    e = carrera(options_return=HUB)
    pedidos = []
    orig = (getattr(audio, 'resultados_busqueda'), audio.descargar_url_async)
    audio.resultados_busqueda = lambda: [{'url': f'u{i}', 'title': f't{i}'} for i in range(3)]
    audio.descargar_url_async = lambda u: pedidos.append(u)
    try:
        probar_direccion('options_screen', e, '-')
        ir_a(e, 'AGREGAR MÚSICA'); cuadro(e, [tecla(pygame.K_RETURN)])
        assert e['opt_input_activo'] and e['opt_view'] == 'playlist'
        cuadro(e, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=0, unicode='a', scancode=0)])
        assert e['opt_url'] == 'a'
        ir_a(e, 'RESULTADO'); cuadro(e, [tecla(pygame.K_RETURN)])
        assert pedidos == ['u0'] and not e['opt_input_activo'], pedidos
    finally:
        audio.resultados_busqueda, audio.descargar_url_async = orig
    e = abrir('menu', {'menu_step': 'main'})
    assert cuadro(e, [tecla(pygame.K_o, 'START')]) == 'options_screen'
    print("  test_opciones_sin_mouse: OK")


def test_foco_propio_accion_y_volver():
    """Pantallas que ya mueven su foco: A hace la acción principal y B vuelve."""
    from alpha_football.ui import ojeador_screen as OJ, ofertas_dt_screen as OD
    e = abrir('menu', {'menu_step': 'main'})
    enter(e); assert e['menu_step'] == 'select_country'
    cuadro(e); esc(e); assert e['menu_step'] == 'main'
    e = abrir(HUB, en_hub())
    assert enter(e) not in (None, HUB) or e.get('hub_avance')   # JUGAR / CONTINUAR
    e = abrir('options_screen', carrera(options_return=HUB))
    assert esc(e) == HUB
    for nombre in ('career_screen', 'album_screen', 'stats_screen', 'otras_ligas_screen', 'objetivos_screen', 'noticias_screen',
                   'copa_screen', 'copa_nacional_screen'):
        e = abrir(nombre, carrera())
        assert esc(e) in (HUB, 'volver'), (nombre, 'B no vuelve')
    e = abrir('contrato_dt_screen', carrera(contrato_modo='ver'))
    assert esc(e) == HUB
    e = abrir('negociacion_screen', con_negociacion())
    enter(e); assert e['neg'].get('msg')
    assert esc(e) == HUB
    for hacer, destino in ((enter, 'match_screen'), (esc, HUB)):
        e = abrir('prepartido_screen', con_partido())
        if e.get('prensa_overlay'):                      # la conferencia previa captura el foco
            from alpha_football.ui import prensa_overlay as PO
            fin = pygame.time.get_ticks() + 5500
            while PO._al_dia(e['prensa_overlay'])['desde'] is None:
                assert pygame.time.get_ticks() < fin, 'la rueda no abre'
                cuadro(e); pygame.time.wait(15)
            assert not NAV._vista['propio'] and NAV.enfocado() is not None
            esc(e); cuadro(e); cuadro(e)
        assert not e.get('prensa_overlay'), e.get('prensa_overlay')
        assert hacer(e) == destino

    orig = (OJ.N.recomendaciones_ojeador, OJ.N.iniciar_negociacion, OD.EN.ofertas_activas)
    e = carrera(); otro = e['liga'].equipos[5]
    OJ.N.recomendaciones_ojeador = lambda est: [(otro.jugadores[0], otro, 'titular', 1_000_000, 'porque sí')]
    OJ.N.iniciar_negociacion = lambda *a: 'negociacion_screen'
    OD.EN.ofertas_activas = lambda est: []
    try:
        abrir('ojeador_screen', e); assert enter(e) == 'negociacion_screen'
        abrir('ojeador_screen', e); assert esc(e) == HUB
        e = abrir('ofertas_dt_screen', carrera()); assert esc(e) not in (None, 'ofertas_dt_screen')
    finally:
        OJ.N.recomendaciones_ojeador, OJ.N.iniciar_negociacion, OD.EN.ofertas_activas = orig
    print("  test_foco_propio_accion_y_volver: OK")


def test_pantallas_de_paso():
    """Las de «continuar»: A las pasa."""
    from alpha_football.ui import despido_screen as DS
    liga = carrera()['liga']
    orig = DS.D.cambiar_de_club
    DS.D.cambiar_de_club = lambda est, eq: None
    try:
        e = abrir('despido_screen', carrera(despido_pendiente={
            'titulo': '¡DESPEDIDO!', 'motivo': 'x', 'opciones': [liga.equipos[3], liga.equipos[4]]}))
        assert enter(e) == 'contrato_dt_screen'
    finally:
        DS.D.cambiar_de_club = orig
    e = abrir('veredicto_screen', carrera(veredicto_pendiente={'correo_id': -1}))
    assert enter(e) not in (None, 'veredicto_screen') or e.get('veredicto_paso')
    e = carrera()
    e['datos_carrera']['gala_premio_pendiente'] = [{'premio': 'balon_oro', 'fecha': '2027-10-25', 'datos': {
        'ganador': {'nombre': 'Uno Primero', 'equipo': 'X'}, 'podio': []}}]
    abrir('gala_balon_screen', e)
    assert enter(e) == HUB
    e = abrir('promo_releg_screen', carrera(promo_releg_data={'ascendidos': [], 'descendidos': []}))
    assert enter(e) == HUB
    e = carrera()
    from alpha_football import momentos
    if momentos.campeon_de_liga(e):         # si quedó campeón, el festejo va primero
        momentos.visto(e, momentos.pendiente(e))
    e = abrir('resumen_temporada_screen', e)
    assert enter(e) not in (None, 'resumen_temporada_screen')
    print("  test_pantallas_de_paso: OK")


def test_partido_en_vivo():
    e = abrir('match_screen', con_partido())
    assert NAV.blancos(), 'sin botones en el partido'
    cuadro(e, [tecla(pygame.K_RIGHT)])
    assert NAV.enfocado() is not None
    ir_a(e, 'TÁCTICA'); enter(e); cuadro(e)
    assert e['sim_tactico_abierto'] and NAV.enfocado()['texto'] == 'REANUDAR', NAV.enfocado()
    enter(e); cuadro(e)
    assert not e['sim_tactico_abierto']
    print("  test_partido_en_vivo: OK")


def test_momentos_con_control():
    from alpha_football import momentos
    e = carrera()
    momentos.descenso(e, 1)
    abrir('momentos_screen', e)
    e['datos_carrera']['momentos']['cola'] = []
    assert cuadro(e, [tecla(pygame.K_RETURN)]) == 'momento_screen'
    e = abrir('momento_screen', e)
    for _ in range(12):
        d = cuadro(e, [tecla(pygame.K_RETURN)])
        if d:
            break
    assert d == 'momentos_screen'


def test_historias_y_libro():
    """Mueven su propio foco: sin nada pendiente, A abre el libro y B vuelve."""
    e = abrir('historia_screen', carrera())
    assert enter(e) == 'libro_screen'
    e = abrir('libro_screen', carrera())
    assert esc(e) == HUB
    print("  test_historias_y_libro: OK")


def test_estadio_con_control():
    e = abrir('estadio_screen', carrera(animaciones=False))
    assert cuadro(e, [tecla(pygame.K_DOWN, 'DPAD')]) is None and e['estadio_ver']['foco'] == 'nombre'
    assert enter(e) is None and e.get('osk'), 'A en el letrero abre el teclado'
    cuadro(e, [tecla(pygame.K_ESCAPE)])
    assert e['estadio_ver']['texto'] is None and esc(e) == HUB, 'B vuelve'


def test_ciudad_con_control():
    e = abrir('ciudad_screen', carrera(ciudad_hora=14))
    e['mi_equipo'].balance = 900_000_000
    cuadro(e, [tecla(pygame.K_RIGHT)])                       # la cruceta cambia de edificio
    assert e['ciudad_sel'] != 'estadio'
    assert enter(e) is None and e['ciudad_zona'] == e['ciudad_sel'], 'A baja a la zona'
    assert enter(e) is None and e['ciudad_confirma']['si'], 'y abajo pide confirmación'
    assert esc(e) is None and 'ciudad_confirma' not in e, 'B la cierra'
    enter(e); enter(e)
    assert e['datos_carrera']['ciudad'][e['mi_equipo'].nombre]['obras'], 'A confirma la obra'
    assert esc(e) is None and not e['ciudad_zona'], 'B sube'
    assert esc(e) == HUB
    print("  test_ciudad_con_control: OK")


def test_tamano_del_club_con_control():
    e = abrir('crecimiento_screen', carrera(crece_pilar=1))
    cuadro(e, [tecla(pygame.K_RIGHT)])                       # la cruceta cambia de pilar
    assert e['crece_pilar'] == 2
    assert enter(e) == 'finanzas_screen', 'A lleva a donde se arregla'
    assert esc(e) == HUB
    print("  test_tamano_del_club_con_control: OK")


def test_todas_cubiertas():
    """Va al final: toda pantalla registrada se ha abierto en alguna prueba de arriba."""
    faltan = sorted(set(juego.MODULOS_PANTALLA) - ABIERTAS)
    assert not faltan, faltan
    print(f"  test_todas_cubiertas: {len(juego.MODULOS_PANTALLA)} pantallas: OK")


if __name__ == '__main__':
    for _n, _f in list(globals().items()):
        if _n.startswith('test_') and callable(_f):
            _f()
    print("OK test_control_pantallas")
