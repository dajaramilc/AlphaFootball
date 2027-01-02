# partes: 4
"""Crear tu propio club: la regla del club pobre, la plantilla, la fundación desde las pantallas (con teclado),
ligas y calendario sin rastros del reemplazado, patrocinadores, rivales, noticias, guardado y dos temporadas."""
import sys, os, copy, random, logging, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
random.seed(7)
screen = pygame.display.set_mode((1280, 720))
os.chdir(tempfile.mkdtemp())          # los slots de la prueba van a una carpeta temporal

import main as juego                  # instala el get de eventos por cuadro
from arranque import mis_partes
from alpha_football import club_propio as CP, competiciones, directiva as D, engine, finanzas as F, patrocinios as P
from alpha_football import paises, rivalidades as RV
from alpha_football.data.clasicos import es_clasico
from alpha_football.data.procedencia_clubes import club_real
from alpha_football.ui import ayuda, crear_club_screen as C, menu, navegacion as NAV
from alpha_football.ui.league_screen import inicializar_calendario_liga
from alpha_football.ui.match_screen import finalizar_jornada_liga, _ments
from alpha_football.ui import resumen_temporada_screen as R, save_slots_screen as SS

PAISES = ('inglaterra', 'colombia')          # uno de Europa y uno de Sudamérica


class _Errores(logging.Handler):
    def __init__(self):
        super().__init__(logging.ERROR); self.mensajes = []

    def emit(self, record):
        self.mensajes.append(record.getMessage())


errores = _Errores()
logging.getLogger().addHandler(errores)


# ════════════════════════════════════════════════════════════ como main.py
def cuadro(e, *eventos):
    e.setdefault('current_screen', 'menu')
    juego._cached_frame_events = NAV.procesar(e, list(eventos), 'menu')
    NAV.empezar()
    destino = menu.render(screen, e)
    NAV.terminar(screen, e, 'menu')
    return destino


def tecla(k, letra=''):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=letra, scancode=0)


def pulsar(e, *teclas):
    destino = None
    for k in teclas:
        destino = cuadro(e, tecla(k)) or destino
        cuadro(e)
    return destino


def ir_con_flechas(e, rect):
    """Lleva el foco a ese botón solo con las flechas, por el camino que ofrece la pantalla."""
    blancos = NAV.blancos()
    actual = NAV.enfocado()
    inicio = blancos.index(actual) if actual in blancos else NAV._principal(blancos)
    meta = next((i for i, b in enumerate(blancos) if b['rect'] == rect), None)
    assert meta is not None, (e.get('menu_step'), rect)
    caminos, cola = {inicio: []}, [inicio]
    while cola:
        i = cola.pop(0)
        for k, (dx, dy) in NAV.FLECHAS.items():
            v = NAV.vecino(blancos, blancos[i]['rect'], dx, dy)
            if v is not None and v not in caminos:
                caminos[v] = caminos[i] + [k]
                cola.append(v)
    assert meta in caminos, f"no se llega con las flechas a {rect} en {e.get('menu_step')}"
    e['nav_raton'] = False
    pulsar(e, *caminos[meta])
    assert NAV.enfocado()['rect'] == rect, (e.get('menu_step'), rect, NAV.enfocado())


def nueva_partida(pais, paso='select_division'):
    NAV.reiniciar()
    e = {'menu_step': paso, 'selected_country_id': pais, 'music_started': True, 'current_screen': 'menu'}
    cuadro(e); cuadro(e)
    return e


def confirmar_dt(e):
    e.update(dt_nombre='Profe Prueba', dt_nac_sel='Colombia', dt_empezar=True)
    for _ in range(3):
        if cuadro(e) == 'contrato_dt_screen':
            return e
    raise AssertionError(f"no empezó la carrera: {e.get('menu_step')} {errores.mensajes[-3:]}")


def fundar(pais, historia, semilla=1, division=None, rivales=2):
    e = nueva_partida(pais)
    e['club_nuevo'] = b = CP.borrador_nuevo(pais, division, semilla)
    CP.aplicar_historia(b, historia)
    b['identidad']['escudo'] = C.sortear_escudo(random.Random(semilla))
    C.entrar(e)
    liga = C.liga_plaza(e)
    b['rivales'] = [x.nombre for x in liga.equipos if x.nombre != b['reemplaza']][:rivales]
    assert C.fundar(e), (e.get('menu_error'), errores.mensajes[-3:])
    cuadro(e)
    return confirmar_dt(e), b


def clubes(e):
    return [x for k in ('primera_division', 'segunda_division') for l in e[k].values() for x in l.equipos]


# ════════════════════════════════════════════════════════════ pruebas
def test_regla_del_club_pobre():
    for pais in paises.PAISES:
        tipo = pais['liga_id']
        ultima = 2 if paises.tiene_2a(tipo) else 1
        for clave, h in CP.HISTORIAS.items():
            lo, hi = h['limites']['dinero']
            for dinero in range(lo, hi + 1):
                params = dict(h['base'], dinero=dinero)
                divs = CP.divisiones_de(tipo, params)
                assert divs[-1] == ultima
                if CP.es_pobre(params):
                    assert divs == (ultima,), (tipo, clave, dinero)
        for clave in ('cantera', 'tacano', 'gigante', 'barrio'):          # las historias pobres, siempre abajo
            b = CP.borrador_nuevo(pais['codigo'], 1, 3)
            CP.aplicar_historia(b, clave)
            assert b['division'] == ultima and not (ultima == 2 and CP.fijar_division(b, 1)), (tipo, clave)
    b = CP.borrador_nuevo('inglaterra', 1, 3)
    CP.aplicar_historia(b, 'personalizada')
    assert b['division'] == 1
    CP.fijar_parametro(b, 'dinero', 2)          # empobrecer baja de división; volver a tener plata, regresa
    assert b['division'] == 2 and not CP.fijar_division(b, 1)
    CP.fijar_parametro(b, 'dinero', 3)
    assert b['division'] == 1
    print("  test_regla_del_club_pobre: OK")


def test_plantillas_validas():
    for pais in ('inglaterra', 'espana', 'colombia', 'argentina', 'arabia', 'mls'):
        nombre_pais = CP.pais_de_codigo(pais)['nombre']
        medias = {}
        for historia in CP.ORDEN_HISTORIAS:
            b = CP.borrador_nuevo(pais, None, 11)
            CP.aplicar_historia(b, historia)
            liga = copy.deepcopy(menu.load_division_teams(pais, b['division']))
            liga.division = b['division']
            objetivo = CP.media_objetivo(liga.equipos, b['params']['calidad'], liga.tipo)
            club, viejo = CP.preparar(b, liga)
            js = club.jugadores
            assert 23 <= len(js) <= 25 and sum(j.posicion == 'POR' for j in js) >= 2
            assert len({j.id for j in js}) == len(js) == len({(j.nombre, j.apellido) for j in js})
            assert abs(club.ovr_promedio - objetivo) <= 1, (pais, historia, club.ovr_promedio, objetivo)
            assert sum(j.nacionalidad == nombre_pais for j in js) >= len(js) * 0.3
            assert all(j.salario > 0 and j.contrato_anios >= 1 and j.potencial >= j.overall for j in js)
            ingresos = F.ingresos_esperados(club, liga.tipo, liga.division)
            assert F.masa_salarial(club) <= max(ingresos, len(js) * F.SALARIO_MIN), (pais, historia)
            assert viejo not in liga.equipos and club in liga.equipos and len(liga.equipos) == 12
            assert CP.objetivo_de(b, liga) in [p for p, _ in CP.opciones_objetivo(liga.tipo, b['division'], 12)]
            medias[historia] = club.ovr_promedio
        assert medias['magnate'] > medias['barrio'], (pais, medias)
        assert CP.validar(dict(b, nombre='Narconal'))
    print("  test_plantillas_validas: OK")


def revisar_carrera(e, b):
    mi, liga = e['mi_equipo'], e['liga']
    cp = CP.activo(e)
    assert cp and cp['historia'] == b['historia'] and mi.nombre == b['nombre']
    viejo = cp['reemplazado']
    nombres = [x.nombre for x in clubes(e)]
    assert viejo not in nombres and len(nombres) == len(set(nombres))
    assert all(x.rival != viejo for x in clubes(e))
    assert all(len({j.id for j in x.jugadores}) == len(x.jugadores) for x in clubes(e))
    otros = {j.id for x in clubes(e) if x is not mi for j in x.jugadores}
    assert not otros & {j.id for j in mi.jugadores}, "tus jugadores no se repiten en otro club"
    assert len(liga.equipos) == 12 and mi in liga.equipos and liga.division == b['division']
    assert len(set(__import__('alpha_football.identidad', fromlist=['x']).dorsales(mi).values())) == len(mi.jugadores)

    inicializar_calendario_liga(liga)
    del_calendario = {i for p in liga.calendario for i in (p.local_id, p.visitante_id)}
    assert mi.id in del_calendario and del_calendario == {x.id for x in liga.equipos}
    for tipo in ('champions', 'europa', 'libertadores', 'sudamericana'):
        try:
            participantes = competiciones.clasificados(e, tipo)
        except (KeyError, ValueError):
            continue
        for p in participantes or []:
            n = str(p.get('nombre', '') if isinstance(p, dict) else getattr(p, 'nombre', p))
            assert n != viejo and club_real(n) != club_real(viejo), (tipo, n, viejo)

    datos = P.datos(e)
    firmados = [c for c in datos['contratos'].values() if c]
    assert datos['club'] == mi.nombre and len(firmados) >= 2, datos
    for rival in cp['rivales']:
        r = next(x for x in clubes(e) if x.nombre == rival)
        assert es_clasico(mi, r) and es_clasico(r, mi), rival

    news = [n for n in e['datos_carrera']['noticias'] if mi.nombre in n.get('titular', '') + n.get('cuerpo', '')]
    assert len(news) >= 3, [n.get('titular') for n in news]
    assert any(viejo in n['titular'] for n in news), (viejo, mi.nombre, [n['titular'] for n in e['datos_carrera']['noticias']])
    assert any(m.get('asunto') == f"Bienvenido a {mi.nombre}" for m in correos(e))

    D.definir_objetivo(e)
    assert e['datos_carrera']['objetivo']['pos_max'] == cp['meta']['pos_max'], e['datos_carrera']['objetivo']
    assert e['datos_carrera']['confianza'] == {1: 85, 2: 70, 3: 55}[b['params']['exigencia']]
    assert F.popularidad(e) == CP.popularidad_inicial(b['params']['hinchada'])
    assert mi.balance == CP.saldo_inicial(liga.tipo, liga.division, b['params']['dinero'])


def correos(e):
    dc = e['datos_carrera']
    encontrados, cola = [], [dc]
    while cola:
        x = cola.pop()
        if isinstance(x, dict):
            if 'asunto' in x:
                encontrados.append(x)
            cola.extend(x.values())
        elif isinstance(x, list):
            cola.extend(x)
    return encontrados


def test_cada_historia_en_europa_y_sudamerica():
    marcas = {}
    for i, historia in enumerate(CP.ORDEN_HISTORIAS):
        for pais in PAISES:
            e, b = fundar(pais, historia, semilla=20 + i)
            revisar_carrera(e, b)
            marcas[historia, pais] = sorted(c['marca'] for c in P.datos(e)['contratos'].values() if c)
    de_casa = [m for m, _r, _p in CP.MARCAS_DE_CASA['barrio']]
    assert any(m in de_casa for m in marcas['barrio', 'colombia']), marcas['barrio', 'colombia']
    assert not any(m in de_casa for m in marcas['magnate', 'inglaterra'])
    print("  test_cada_historia_en_europa_y_sudamerica: OK")


def test_recorrido_completo_con_teclado():
    for pais in PAISES:
        e = nueva_partida(pais)
        pulsar(e, pygame.K_DOWN, pygame.K_RETURN)           # ese paso mueve su propio foco
        assert e['menu_step'] == 'club_historia', e['menu_step']
        filas = dict(zip(CP.ORDEN_HISTORIAS, C.rects_historias()))
        ir_con_flechas(e, filas['cantera'])
        pulsar(e, pygame.K_RETURN)
        assert e['club_nuevo']['historia'] == 'cantera'
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'club_nombre'
        ir_con_flechas(e, C.rect_campo(0))
        pulsar(e, pygame.K_RETURN)
        assert e['club_campo'] == 'nombre' and e['texto_activo']
        for _ in range(C.CP.MAX_NOMBRE):
            cuadro(e, tecla(pygame.K_BACKSPACE))
        for letra in "Los Sin Nombre FS":          # la S y la F se escriben: no disparan atajos
            cuadro(e, tecla(ord(letra.lower()), letra))
        assert e['club_nuevo']['nombre'] == "Los Sin Nombre FS" and e['menu_step'] == 'club_nombre'
        pulsar(e, pygame.K_ESCAPE)
        assert e['club_campo'] is None and e['menu_step'] == 'club_nombre'
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'club_escudo'
        ir_con_flechas(e, C.rects_siluetas()[3])
        pulsar(e, pygame.K_RETURN)
        ir_con_flechas(e, C.rects_colores()[6])
        pulsar(e, pygame.K_RETURN)
        ident = e['club_nuevo']['identidad']
        assert ident['escudo'][0] == list(C.escudos.SILUETAS)[3] and ident['principal'] == C.COLORES[6]
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'club_plaza' and e['club_nuevo']['division'] == 2
        ir_con_flechas(e, C.rects_divisiones()[0])
        pulsar(e, pygame.K_RETURN)
        assert e['club_nuevo']['division'] == 2 and e.get('menu_error'), "el pobre no entra en 1ª"
        ir_con_flechas(e, C.rects_plazas()[2])
        pulsar(e, pygame.K_RETURN)
        plaza = e['club_nuevo']['reemplaza']
        assert plaza == C.liga_plaza(e).equipos[2].nombre
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'club_rivales'
        nombre, _eq, rect = next(c for c in C._candidatos(e) if c[0] not in e['club_nuevo']['rivales'])
        ir_con_flechas(e, rect)
        pulsar(e, pygame.K_RETURN)
        assert nombre in e['club_nuevo']['rivales']
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'club_numeros'
        ir_con_flechas(e, C.rect_control(3)[0])
        pulsar(e, pygame.K_RETURN)
        assert e['club_nuevo']['params']['cantera'] == 4
        ir_con_flechas(e, C.rects_metas(5)[1])
        pulsar(e, pygame.K_RETURN)
        assert e['club_nuevo']['objetivo'] == 4
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'club_resumen'
        elegido = copy.deepcopy(e['club_nuevo'])
        for _ in range(6):                          # volver hasta la historia no pierde nada
            pulsar(e, pygame.K_ESCAPE)
        assert e['menu_step'] == 'club_historia' and e['club_nuevo'] == elegido
        pulsar(e, pygame.K_ESCAPE)
        assert e['menu_step'] == 'select_division'
        pulsar(e, pygame.K_c)
        assert e['menu_step'] == 'club_historia' and e['club_nuevo'] == elegido
        pulsar(e, pygame.K_f)
        assert e['menu_step'] == 'club_resumen'
        ir_con_flechas(e, C.R_SIGUIENTE)
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'dt_setup' and e['pending_equipo'].nombre == "Los Sin Nombre FS"
        pulsar(e, pygame.K_ESCAPE)                  # volver desde el DT deja la liga como estaba
        assert e['menu_step'] == 'club_resumen' and 'club_fundado' not in e and e.get('pending_equipo') is None
        pulsar(e, pygame.K_RETURN)
        assert e['menu_step'] == 'dt_setup'
        confirmar_dt(e)
        assert e['mi_equipo'].nombre == "Los Sin Nombre FS" and CP.activo(e)['reemplazado'] == plaza
        assert CP.activo(e)['meta']['pos_max'] == 4
    print("  test_recorrido_completo_con_teclado: OK")


def test_fundar_sin_tocar_nada_y_desde_elegir_club():
    e = nueva_partida('colombia', 'select_team')
    e.update(selected_division=2, selected_liga_obj=menu.load_division_teams('colombia', 2))
    cuadro(e); cuadro(e)
    pulsar(e, pygame.K_c)
    assert e['menu_step'] == 'club_historia' and e['club_nuevo']['division'] == 2
    pulsar(e, pygame.K_ESCAPE)
    assert e['menu_step'] == 'select_team'
    pulsar(e, *[pygame.K_DOWN] * 7, pygame.K_RETURN)        # con las flechas hasta el botón de abajo
    assert e['menu_step'] == 'club_historia', e['menu_step']
    pulsar(e, pygame.K_f, pygame.K_RETURN)
    assert e['menu_step'] == 'dt_setup', (e['menu_step'], e.get('menu_error'))
    confirmar_dt(e)
    assert CP.activo(e)
    e = nueva_partida('mls')
    pulsar(e, pygame.K_c, pygame.K_f, pygame.K_RETURN)
    assert e['menu_step'] == 'dt_setup'
    confirmar_dt(e)
    assert CP.activo(e) and e['liga'].division == 1
    print("  test_fundar_sin_tocar_nada_y_desde_elegir_club: OK")


def test_fundacion_en_escena():
    from alpha_football import momentos
    from alpha_football.ui import momento_screen as MS
    for historia in ('barrio', 'magnate'):
        e, _b = fundar('colombia', historia)
        m = momentos.pendiente(e)
        assert m['tipo'] == 'fundacion' and m['historia'] == historia and m['plaza'] and m['club'] == e['mi_equipo'].nombre
        esc = MS.Escena(e, m)
        for a, (ms, _x, _y) in enumerate(esc.actos):
            MS.pintar(screen, esc, a, ms)
    assert set(CP.HISTORIAS) | {'personalizada'} == set(MS.FUNDACIONES)
    assert CP.corto_de("Vecinos de Buga") == "Buga"
    print("  test_fundacion_en_escena: OK")


def test_pantallas_y_ayuda():
    e = nueva_partida('inglaterra')
    C.entrar(e)
    for paso in C.PASOS:
        e['menu_step'] = paso
        cuadro(e); cuadro(e)
        items = ayuda._ayuda_menu(e)
        assert len(items) >= 2 and all(len(t) <= 110 and pygame.Rect(0, 0, 1280, 720).contains(r)
                                       for r, _n, t in items), paso
        blancos = NAV.blancos()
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
        sueltos = [b['texto'] for k, b in enumerate(blancos) if k not in vistos]
        assert not sueltos, (paso, sueltos)
    print("  test_pantallas_y_ayuda: OK")


def test_guardar_y_cargar():
    e, b = fundar('colombia', 'barrio', semilla=5, rivales=3)
    mi = e['mi_equipo']
    antes = (mi.nombre, mi.rival, list(mi.rivales_extra), mi.identidad, CP.activo(e), mi.ciudad, mi.balance)
    SS.guardar_slot(e, 1)
    cargado = {}
    assert menu._cargar_slot(cargado, 1, 'prueba'), errores.mensajes[-3:]
    mi = cargado['mi_equipo']
    assert (mi.nombre, mi.rival, list(mi.rivales_extra), mi.identidad, CP.activo(cargado), mi.ciudad,
            mi.balance) == antes
    assert C.escudos.ficha(mi) == tuple(b['identidad']['escudo'][:3]) + (str(b['identidad']['escudo'][3]),)
    print("  test_guardar_y_cargar: OK")


def _temporada(e):
    D.definir_objetivo(e)
    liga, mi = e['liga'], e['mi_equipo']
    inicializar_calendario_liga(liga)
    for _ in range(liga.num_jornadas):
        p = next((p for p in liga.calendario if p.jornada == liga.jornada_actual
                  and mi.id in (p.local_id, p.visitante_id) and not p.jugado), None)
        if p is None:
            break
        loc = next(x for x in liga.equipos if x.id == p.local_id)
        vis = next(x for x in liga.equipos if x.id == p.visitante_id)
        r = engine.simular_partido(loc, vis, **_ments(loc, vis, mi))
        casa = loc is mi                                    # como en el partido: el historial y luego las noticias
        RV.anotar(e, (vis if casa else loc).nombre, r.goles_local if casa else r.goles_visitante,
                  r.goles_visitante if casa else r.goles_local, casa)
        finalizar_jornada_liga(e, liga, mi, p, r.goles_local, r.goles_visitante)
    R.avanzar_nueva_temporada(e)
    if e.get('despido_pendiente'):
        D.cambiar_de_club(e, e['despido_pendiente']['opciones'][0])


def test_dos_temporadas():
    for pais, historia in mis_partes((('inglaterra', 'magnate'), ('colombia', 'cantera'), ('argentina', 'gigante'),
                                      ('espana', 'laboratorio'))):
        e, b = fundar(pais, historia, semilla=31)
        nombre, viejo = e['mi_equipo'].nombre, CP.activo(e)['reemplazado']
        inicio = len(errores.mensajes)
        for _ in range(2):
            _temporada(e)
        assert not errores.mensajes[inicio:], errores.mensajes[inicio:][:5]
        assert e['temporada'] == 3
        nombres = [x.nombre for x in clubes(e)]
        assert nombres.count(nombre) == 1 and viejo not in nombres, (historia, viejo)
        cp = e['datos_carrera']['club_propio']
        assert len(cp['hitos']) == len(set(cp['hitos']))
        print(f"    {historia}/{pais}: hitos {cp['hitos']}, sigue {'al mando' if CP.activo(e) else 'sin mí'}")
    print("  test_dos_temporadas: OK")


def test_partida_sin_club_propio_sigue_igual():
    e = {'datos_carrera': {}, 'mi_equipo': None}
    assert CP.activo(e) is None and CP.factor_tope(e, 0.7) == 0.7 and CP.factor_venta(e, None) == 1.0
    assert CP.ajuste_presupuesto(e, 1000, 1, 0) == (0, '') and CP.piso_popularidad(e) == 0.0
    assert CP.patrocinios_iniciales(e, random.Random(1)) is None and CP.generar_jornada(e) == 0
    print("  test_partida_sin_club_propio_sigue_igual: OK")


if __name__ == '__main__':
    pruebas = [f for n, f in dict(globals()).items() if n.startswith('test_')]
    fallos = 0
    for prueba in pruebas:
        try:
            prueba()
        except Exception:
            import traceback; traceback.print_exc()
            fallos += 1
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallos else 0)
