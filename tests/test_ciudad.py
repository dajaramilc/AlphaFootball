"""Ciudad deportiva: lógica, efectos, guardado, dos temporadas y recorrido de la pantalla con teclado y ratón."""
import copy, sys, os, json, random
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_AQUI))
sys.path.insert(0, _AQUI)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None

from alpha_football import ciudad as C, ciudad_sucesos as CS, directiva as DI, finanzas as F, energia as EN, cantera as CA, calendario as CAL
from alpha_football.ciudad_datos import BUENOS, MALOS, PAREJAS, RAMAS, SUCESOS
from alpha_football.models import EstadoJuego
from alpha_football.ui import ciudad_screen as S, ciudad_dibujo as D, navegacion as NAV, ayuda, salto_rapido
from test_calendario import _e


_BASES = {}


def rico(tipo='premier', idx=0, caja=900_000_000):
    if (tipo, idx) not in _BASES:                           # cargar las ligas es lo lento
        _BASES[tipo, idx] = _e(tipo, idx)
    e = copy.deepcopy(_BASES[tipo, idx])
    C.asegurar(e)
    e['mi_equipo'].balance = caja
    return e


def parejo(e, n):
    """Deja las diez en nivel n tanto de herencia como de hoy (club «típico»)."""
    c = C.asegurar(e)
    for k in C.ORDEN:
        c['nivel'][k] = c['ref'][k] = n


def saltar(e, dias):
    """Hace como si hubieran pasado `dias` de calendario sobre las obras en curso."""
    from datetime import date, timedelta
    for o in C.asegurar(e)['obras']:
        o['ultimo'] = (date.fromisoformat(o['ultimo']) - timedelta(days=dias)).isoformat()
    C.revisar_jornada(e, random.Random(5))


def test_nivel_tipico_no_cambia_nada():
    for tipo, idx in (('premier', 0), ('premier', 11), ('betplay', 0)):
        e = _e(tipo, idx)
        c = C.asegurar(e)
        assert set(c['nivel']) == set(C.ORDEN) and all(1 <= v <= 4 for v in c['nivel'].values())
        for efecto in ('taquilla', 'empuje', 'desarrollo', 'recuperacion', 'lesion_dias', 'lesion_prob',
                       'camisetas', 'patrocinio'):
            assert C.factor(e, efecto) == 1.0, (tipo, efecto)
        assert all(C.extra(e, k) == 0 for k in C.ORDEN) and C.mantenimiento_anual(e) == 0
    print("  nivel típico: factores 1.0 y sin mantenimiento: OK")


def test_construir_reglas_y_efectos():
    e = rico()
    parejo(e, 3)
    mi = e['mi_equipo']
    precio, antes = C.costo(e, 'estadio'), mi.balance
    ok, msg = C.construir(e, 'estadio')
    assert ok, msg
    assert mi.balance == antes - precio and F.libro(e)['obras'] == precio
    assert not C.construir(e, 'estadio')[0], "no dos veces el mismo"
    assert C.construir(e, 'gimnasio')[0]
    ok, motivo = C.puede_construir(e, 'clinica')
    assert not ok and motivo, "máximo dos obras"
    assert C.nivel(e, 'estadio') == 3
    saltar(e, 400)
    assert C.nivel(e, 'estadio') == 4 and C.nivel(e, 'gimnasio') == 4 and not C.asegurar(e)['obras']
    assert C.factor(e, 'taquilla') > 1 and C.factor(e, 'empuje') > 1 and C.factor(e, 'recuperacion') > 1
    assert C.mantenimiento_anual(e) > 0
    asuntos = [m.get('asunto', '') for m in e['datos_carrera']['correo']]
    assert 'Obra terminada: Estadio' in asuntos and 'Obra terminada: Gimnasio' in asuntos, asuntos
    j = mi.jugadores[0]
    C.marcar(e)
    assert j.f_gimnasio > 1
    saldo = mi.balance
    r = F.procesar_jornada(e, True, 1, 0)
    assert r['mantenimiento'] > 0 and F.libro(e)['mantenimiento'] == r['mantenimiento']
    assert mi.balance < saldo + r['taquilla'] + r['patrocinio'] + 10 ** 8

    for k in C.ORDEN:
        C.asegurar(e)['nivel'][k] = 5
    C.marcar(e)
    assert C.costo(e, 'estadio') == 0 and not C.puede_construir(e, 'estadio')[0]
    assert j.f_campo > 1 and j.f_clinica_prob < 1 and EN.dias_con_clinica(j, 30) < 30
    plus = C.extra(e, 'academia')
    assert plus == 2
    con = CA.generar_canterano(e, mi, random.Random(3))
    C.asegurar(e)['nivel']['academia'] = C.asegurar(e)['ref']['academia']
    normal = CA.generar_canterano(e, mi, random.Random(3))
    assert con.potencial >= normal.potencial and con.overall >= normal.overall, (con.overall, normal.overall)
    C.asegurar(e)['nivel']['academia'] = 5
    C.desmarcar(mi)
    assert not hasattr(j, 'f_campo')

    pobre = rico(caja=10)
    assert not C.construir(pobre, 'academia')[0] and pobre['mi_equipo'].balance == 10
    print("  construir, límites, efectos y mantenimiento: OK")


def test_ficha_y_partida_vieja():
    e = rico()
    for k in C.ORDEN:
        for n in range(1, 6):
            filas = C.efectos(e, k, n)
            assert filas and all(r and v for r, v in filas), (k, n)
        assert len(C.INSTALACIONES[k]['niveles']) == 5
    vieja = _e()
    vieja['datos_carrera'].pop('ciudad', None)
    assert C.factor(vieja, 'taquilla') == 1.0 and C.extra(vieja, 'academia') == 0
    C.revisar_jornada(vieja)
    assert C.nombre_club(vieja) in vieja['datos_carrera']['ciudad']
    vieja['datos_carrera']['ciudad'] = {C.nombre_club(vieja): {'nivel': 'roto'}}
    assert set(C.asegurar(vieja)['nivel']) == set(C.ORDEN)
    print("  textos de la ficha, partida vieja y datos rotos: OK")


def test_partida_vieja_recibe_la_ciudad_de_su_club():
    e = _e()
    nombre = C.nombre_club(e)
    hoy = C.niveles_de_club(e['mi_equipo'], *C._division(e))
    todas = e['datos_carrera'].setdefault('ciudad', {})
    k_obra, k_hecha = [k for k in C.ORDEN if hoy[k] > 1][:2]
    ref = {k: 1 for k in C.ORDEN_VIEJO}
    todas[nombre] = {'ref': dict(ref), 'nivel': {**ref, k_hecha: 2}, 'obras': [{'k': k_obra, 'a': 2, 'total': 10, 'hechos': 3}]}
    c = C.asegurar(e)
    for k in C.ORDEN:
        if k in (k_obra, k_hecha):
            assert c['ref'][k] == 1, k                          # lo tuyo no se toca
        else:
            assert c['ref'][k] == c['nivel'][k] == hoy[k], k    # y lo demás, sin ventaja
    assert C.extra(e, k_hecha) == 1 and C.mantenimiento_anual(e) == C.mantenimiento_de(e, k_hecha, 1)
    c['ref'] = dict(c['ref'], **{k_hecha: 1})
    antes = json.dumps(c, sort_keys=True)
    assert json.dumps(C.asegurar(e), sort_keys=True) == antes   # una sola vez
    print("  partida vieja: recibe la ciudad de su club sin perder lo construido: OK")


def test_cambiar_de_club():
    e = rico()
    parejo(e, 3)
    primero = e['mi_equipo']
    assert C.construir(e, 'tienda')[0]
    saltar(e, 400)
    nombre = C.nombre_club(e)
    otro = e['liga'].equipos[5]
    C.desmarcar(primero)
    e['mi_equipo'] = otro
    assert C.nombre_club(e) != nombre and C.asegurar(e) is not None
    assert e['datos_carrera']['ciudad'][nombre]['nivel']['tienda'] == 4
    e['mi_equipo'] = primero
    assert C.nivel(e, 'tienda') == 4
    print("  cada club guarda su ciudad: OK")


def test_capataz_y_ayuda():
    e = rico()
    parejo(e, 2)
    dc = e['datos_carrera']
    assert C.construir(e, 'academia')[0]
    o = C.obra_de(e, 'academia')
    o['retraso'], o['avisado'], total = 20, False, o['total']                    # la obra mala suerte
    saltar(e, total // 2 + 1)
    assert C.obra_de(e, 'academia')['total'] == total + 20
    assert 'Retraso en la obra: Academia' in [m['asunto'] for m in dc['correo']]
    saltar(e, 400)
    assert C.nivel(e, 'academia') == 3
    dc['confianza'] = 90                                    # contenta: paga una parte, una vez al año
    k = next(k for k in C.ORDEN if C.puede_construir(e, k)[0])
    precio, ayudita, saldo = C.costo(e, k), C.ayuda_directiva(e, k), e['mi_equipo'].balance
    assert ayudita > 0 and C.construir(e, k)[0]
    assert e['mi_equipo'].balance == saldo - precio + ayudita
    assert all(C.ayuda_directiva(e, x) == 0 for x in C.ORDEN)
    print("  capataz y ayuda de la directiva: OK")


def test_objetivo_de_la_directiva():
    tipos = set()
    for tipo, idx in (('premier', 0), ('premier', 11), ('betplay', 0), ('betplay', 9)):
        for t in range(1, 25):                              # siempre pide algo, y se puede pagar
            e = _e(tipo, idx) if t == 1 else e
            e['temporada'] = t
            oc = DI.definir_objetivo_ciudad(e)
            assert oc and oc['texto'] and DI.definir_objetivo_ciudad(e) is oc
            assert not DI.cumplido_secundario(e, oc), oc
            if oc['tipo'] == 'nivel':
                assert oc['meta'] == C.nivel(e, oc['k']) + 1 and C.costo(e, oc['k']) <= e['mi_equipo'].balance
                assert C.pedido(e) == {'k': oc['k'], 'a': oc['meta']}
            tipos.add(oc['tipo'])
    assert {'nivel', 'obra', 'encargados'} <= tipos, tipos

    e = rico()                                              # un pedido de una partida vieja se conserva
    parejo(e, 2)
    C.asegurar(e)['pedido'] = {'k': 'clinica', 'a': 3, 'estado': 'activo', 'hasta': 1}
    oc = DI.definir_objetivo_ciudad(e)
    assert (oc['tipo'], oc['k'], oc['meta']) == ('nivel', 'clinica', 3) and 'pedido' not in C.asegurar(e)
    assert C.construir(e, 'clinica')[0]
    antes = DI.calif_dt(e)
    ev = DI.evaluar_objetivo_secundario(e, 'objetivo_ciudad', 1)
    assert ev['resultado'] == 'cumplido' and DI.calif_dt(e) == antes + DI.CALIF_SECUNDARIO['cumplido'], "en obra al cierre, vale"
    saltar(e, 400)
    DI.revisar_objetivos_secundarios(e)
    DI.revisar_objetivos_secundarios(e)
    assert oc['cumplido'] and sum(m['asunto'].startswith("Objetivo cumplido: Clínica") for m in e['datos_carrera']['correo']) == 1

    e = rico()
    parejo(e, 2)
    DI.definir_objetivo_ciudad(e)
    antes = DI.calif_dt(e)
    assert DI.evaluar_objetivo_secundario(e, 'objetivo_ciudad', 1)['resultado'] == 'fallado'
    assert DI.calif_dt(e) == antes + DI.CALIF_SECUNDARIO['fallado']

    parejo(e, 5)                                            # todo al máximo y con todos los encargados: aún pide
    for k in C.ORDEN:
        assert C.contratar(e, k, C.candidatos(e, k)[0])[0]
    e['temporada'] = 2
    oc = DI.definir_objetivo_ciudad(e)
    assert oc['tipo'] == 'conservar' and C.avance_objetivo(e, oc, al_cierre=True)[0] == 1.0
    print("  objetivo de la directiva: siempre, pagable, migrado, una vez por correo y al cierre: OK")


def test_especialidades_encargados_y_parejas():
    e = rico()
    parejo(e, 2)
    mi = e['mi_equipo']
    assert C.corte_actual(e, 'estadio') is None and not C.elegir_rama(e, 'estadio', 3, 'a')[0]
    C.asegurar(e)['nivel']['estadio'] = 5
    saldo, antes = mi.balance, C.factor(e, 'taquilla')
    assert C.corte_libre(e, 'estadio') == 3 and C.costo_rama(e, 'estadio', 3) == 0
    assert C.elegir_rama(e, 'estadio', 3, 'a')[0] and mi.balance == saldo and C.factor(e, 'taquilla') > antes
    assert C.corte_libre(e, 'estadio') == 5 and C.elegir_rama(e, 'estadio', 5, 'a')[0] and C.ramas_dibujo(e, 'estadio') == 'aa'
    precio = C.costo_rama(e, 'estadio', 3)
    assert precio > 0 and C.elegir_rama(e, 'estadio', 3, 'b')[0] and mi.balance == saldo - precio
    parejo(e, 3)
    assert C.corte_libre(e, 'tienda') is None and C.costo_rama(e, 'tienda', 3) > 0, "heredado: se paga"
    for k in C.ORDEN:
        assert set(RAMAS[k]) == {'a', 'b'} and RAMAS[k]['a']['da'] != RAMAS[k]['b']['da'], k

    e = rico()                                              # sin encargados, todo igual
    assert C.mantenimiento_anual(e) == 0
    tres = C.candidatos(e, 'clinica')
    assert len({x['nombre'] for x in tres}) == 3 and tres == C.candidatos(e, 'clinica')
    assert all(x['bueno'] in BUENOS and (x['malo'] is None or x['malo'] in MALOS) for x in tres)
    assert C.contratar(e, 'clinica', tres[0])[0] and C.mantenimiento_anual(e) == tres[0]['sueldo'] > 0
    assert tres[0]['nombre'] not in [x['nombre'] for x in C.candidatos(e, 'clinica')]
    adios, saldo = C.finiquito(e, 'clinica'), e['mi_equipo'].balance
    assert C.contratar(e, 'clinica', tres[1])[0] and e['mi_equipo'].balance == saldo - adios
    precio, dias = C.costo(e, 'gimnasio'), C.dias(e, 'gimnasio')
    C.contratar(e, 'gimnasio', {**tres[2], 'bueno': 'ahorrador', 'malo': 'lento'})
    assert C.costo(e, 'gimnasio') < precio and C.dias(e, 'gimnasio') > dias

    usados = [k for p in PAREJAS for k in (p['a'], p['b'])]
    assert sorted(usados) == sorted(C.ORDEN)
    parejo(e, 4)
    assert all(C.estado_pareja(e, p) == 'heredada' for p in PAREJAS)
    parejo(e, 3)
    p = C.pareja_de('estadio')
    assert C.estado_pareja(e, p) == 'falta'
    C.asegurar(e)['nivel'][p['a']] = 4
    sola = C.factor(e, 'taquilla')
    C.asegurar(e)['nivel'][p['b']] = 4
    assert C.estado_pareja(e, p) == 'activa' and C.factor(e, 'taquilla') >= sola + .05
    json.dumps(e['datos_carrera']['ciudad'])
    print("  especialidades, encargados y parejas: OK")


def test_sucesos():
    assert len(SUCESOS) >= 16
    for cual, x in SUCESOS.items():
        assert 2 <= len(x['salidas']) <= 3 and x['donde'] in C.ORDEN, cual
        for i in range(len(x['salidas'])):
            e = rico()
            C.construir(e, 'gimnasio')
            CS.lanzar(e, cual)
            base, antes, conf = C._base(e), e['mi_equipo'].balance, DI.confianza(e)
            assert CS.activo(e)['id'] == cual and CS.texto_efectos(e, x['salidas'][i][1])
            ok, dice = CS.resolver(e, i)
            assert ok and dice and CS.activo(e) is None
            assert abs(e['mi_equipo'].balance - antes) <= .02 * base and abs(DI.confianza(e) - conf) <= 6, cual
    e = rico()                                              # una temporada: de tres a cinco, sin repetir
    total = 0
    for j in range(1, 23):
        e['liga'].jornada_actual = j
        C.revisar_jornada(e)
        if CS.activo(e):
            total += 1
            CS.resolver(e, 0)
    assert 3 <= total <= 5, total
    from datetime import date, timedelta
    CS.lanzar(e, 'perro')                                   # si nadie contesta, corre la última salida
    CS.activo(e)['desde'] = (C.hoy(e) - timedelta(days=30)).isoformat()
    C.revisar_jornada(e)
    assert CS.activo(e) is None and any(m['asunto'].startswith("Se decidió solo") for m in e['datos_carrera']['correo'])
    pobre = rico(caja=0)
    CS.lanzar(pobre, 'perro')
    assert not CS.resolver(pobre, 0)[0] and CS.activo(pobre), "sin caja no se paga"
    print(f"  {len(SUCESOS)} sucesos: salidas, límites, frecuencia y vencimiento: OK")


def test_guardado_y_dos_temporadas():
    from test_divisiones_v235 import nuevo_estado, jugar_temporada
    from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada
    random.seed(11)
    e = nuevo_estado()
    e['datos_carrera'] = {}
    CAL.inicializar_calendario_liga(e['liga']) if hasattr(CAL, 'inicializar_calendario_liga') else None
    C.asegurar(e)
    parejo(e, 2)
    e['mi_equipo'].balance = 200_000_000
    assert C.construir(e, 'estadio')[0] and C.construir(e, 'academia')[0]
    nombre = C.nombre_club(e)
    for _t in range(2):
        jugar_temporada(e, user_pts=20)
        C.revisar_jornada(e, random.Random(_t))
        avanzar_nueva_temporada(e)
        C.revisar_jornada(e, random.Random(_t))
    c = e['datos_carrera']['ciudad'][nombre]
    assert [x['k'] for x in c['estrenos']] == ['estadio', 'academia'] or len(c['estrenos']) == 2
    assert e['datos_carrera']['objetivo_ciudad']['temporada'] == e['temporada'] or DI.definir_objetivo_ciudad(e)
    assert c['nivel']['estadio'] == 3 and c['nivel']['academia'] == 3 and not c['obras'], c
    e['mi_equipo'].balance = 100_000_000                  # la temporada nueva trae presupuesto nuevo
    C.elegir_rama(e, 'estadio', 3, 'b')
    C.contratar(e, 'tienda', C.candidatos(e, 'tienda')[0])
    CS.lanzar(e, 'perro')
    ok, msg = C.construir(e, 'clinica')                    # y queda una obra a medias para el guardado
    assert ok, msg
    json.dumps(e['datos_carrera']['ciudad'])
    datos = {"ligas": [e['liga'].to_dict()], "equipo_usuario_id": e['mi_equipo'].id,
             "liga_usuario_id": e['liga'].tipo, "temporada": e['temporada'], **save.campos_divisiones(e)}
    vuelta = EstadoJuego.from_dict(json.loads(json.dumps(EstadoJuego.from_dict(datos).to_dict()))).to_dict()
    assert vuelta['datos_carrera']['ciudad'] == json.loads(json.dumps(e['datos_carrera']['ciudad']))
    print("  dos temporadas y guardar/cargar: OK")


def test_fallas_de_la_revision():
    e = rico()
    c = C.asegurar(e)
    for k in ('residencia', 'analisis', 'plaza'):                       # partida de antes de las tres nuevas
        c['nivel'].pop(k), c['ref'].pop(k)
    assert C.extra(e, 'plaza') == 0
    for k in ('academia', 'residencia'):
        for t in range(1, 30):
            e['temporada'] = t
            assert all(x['bueno'] != 'experto' for x in C.candidatos(e, k))
    e = rico()                                                          # con una obra en marcha no se pide una pareja de dos
    parejo(e, C.NIVEL_PAREJA - 1)
    c = C.asegurar(e)
    c['obras'] = [{'k': 'estadio', 'a': C.NIVEL_PAREJA, 'total': 60, 'hechos': 5, 'ultimo': C.hoy(e).isoformat()}]
    for semilla in range(150):
        o = C.crear_objetivo(e, random.Random(semilla))
        if o['tipo'] == 'pareja':
            p = next(p for p in PAREJAS if p['id'] == o['pareja'])
            assert sum(c['nivel'][k] < C.NIVEL_PAREJA for k in (p['a'], p['b'])) + 1 <= C.MAX_OBRAS
    e = rico()
    s = CS._estado_sucesos(e, C.asegurar(e))
    s['activo'] = {'id': next(iter(SUCESOS)), 'desde': None, 'club': C.nombre_club(e)}
    assert CS.dias_para_responder(e) == 0                               # fecha dañada: se vence, no se cae
    print("  fallas de la revisión: OK")


def _cuadro(e, *eventos):
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    NAV.empezar()
    r = S.render(screen, e)
    NAV.terminar(screen, e, 'ciudad_screen')
    return r


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0)


def _clic(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_pantalla():
    e = rico()
    parejo(e, 2)
    e['ciudad_hora'] = 14
    _cuadro(e)                                             # el telón se abre cuando el taller termina de pintar
    S.V.esperar(20)
    pygame.time.wait(S.MS_TELON + 20)
    assert _cuadro(e) is None and e['ciudad_sel'] == 'estadio'
    vistos = {'estadio'}
    for _ in range(3):
        for k in (pygame.K_LEFT, pygame.K_LEFT, pygame.K_DOWN, pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_DOWN,
                  pygame.K_LEFT, pygame.K_UP, pygame.K_UP, pygame.K_TAB):
            assert _cuadro(e, _tecla(k)) is None
            vistos.add(e['ciudad_sel'])
    assert len(vistos) >= 8, vistos
    for _ in C.ORDEN:
        _cuadro(e, _tecla(pygame.K_TAB))
        vistos.add(e['ciudad_sel'])
    assert vistos == set(C.ORDEN), vistos

    e['ciudad_sel'] = 'gimnasio'
    saldo = e['mi_equipo'].balance
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert e['ciudad_confirma']['k'] == 'gimnasio'
    _cuadro(e, _tecla(pygame.K_ESCAPE))
    assert 'ciudad_confirma' not in e and e['mi_equipo'].balance == saldo
    _cuadro(e, _tecla(pygame.K_c))
    _cuadro(e, _tecla(pygame.K_LEFT))
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert not C.asegurar(e)['obras'], "«todavía no» no construye"
    _cuadro(e, _tecla(pygame.K_RETURN))
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert C.obra_de(e, 'gimnasio') and e['mi_equipo'].balance < saldo

    for k in C.ORDEN:                                      # cada edificio se elige con el ratón
        _cuadro(e, _clic(S.rect_edificio(k).center))
        assert e['ciudad_sel'] == k, k
        assert S.R_PANO.contains(S.rect_edificio(k).clip(S.R_PANO))
    _cuadro(e, _clic(S.rect_edificio('clinica').center))
    _cuadro(e, _clic(S.R_CONSTRUIR.center))
    _cuadro(e, _clic(S.R_SI.center))
    assert C.obra_de(e, 'clinica') and len(C.asegurar(e)['obras']) == 2
    _cuadro(e, _clic(S.rect_edificio('tienda').center))
    _cuadro(e, _clic(S.R_CONSTRUIR.center))
    assert 'ciudad_confirma' not in e, "con dos obras no deja"

    C.asegurar(e)['obras'] = []
    e['ciudad_sel'] = 'tienda'                             # a la derecha del último están los botones de la ficha
    _cuadro(e, _tecla(pygame.K_RIGHT))
    assert e['ciudad_foco'] == 'construir'
    _cuadro(e, _tecla(pygame.K_UP))
    assert e['ciudad_foco'] == 'encargado'
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert e['ciudad_vent']['tipo'] == 'encargado'
    _cuadro(e, _tecla(pygame.K_RIGHT))
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert C.encargado(e, 'tienda') and 'ciudad_vent' not in e
    _cuadro(e, _tecla(pygame.K_ESCAPE))
    assert not e['ciudad_foco'], "Esc suelta la ficha antes de salir"

    C.asegurar(e)['nivel']['tienda'] = 3                   # la inauguración: se salta, y ofrece la especialidad
    C.asegurar(e)['estrenos'] = [{'k': 'tienda', 'a': 3}]
    _cuadro(e)
    assert e['_ciu_estreno']['k'] == 'tienda'
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert C.asegurar(e)['estrenos'], "la primera pulsación solo adelanta"
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert not C.asegurar(e)['estrenos'] and e['ciudad_vent']['tipo'] == 'rama'
    _cuadro(e, _tecla(pygame.K_RIGHT))
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert C.rama_de(e, 'tienda', 3) == 'b'

    CS.lanzar(e, 'perro')
    _cuadro(e, _clic(S.R_SUCESO.center))
    assert e['ciudad_vent']['tipo'] == 'suceso'
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert CS.activo(e) is None and e['ciudad_vent']['dice'] and 'perro' in C.asegurar(e)['adornos']
    _cuadro(e, _tecla(pygame.K_RETURN))
    assert 'ciudad_vent' not in e
    e['ciudad_sel'] = 'analisis'
    _cuadro(e, _tecla(pygame.K_i))
    assert e['ciudad_vent']['tipo'] == 'informe' and len(C.informe_rival(e)) >= 1
    _cuadro(e, _tecla(pygame.K_ESCAPE))
    assert 'ciudad_vent' not in e

    C.asegurar(e)['adornos'] = ['perro', 'mural', 'huerta', 'estatua']
    for hora, est, clima in ((14, 'verano', 'sol'), (23, 'invierno', 'nieve'), (6, 'primavera', 'lluvia'), (18, 'otoño', 'nubes')):
        for n in range(1, 6):
            parejo(e, n)
            C.asegurar(e)['ramas'] = {k: {'3': 'a', '5': 'b'} for k in C.ORDEN}
            C.asegurar(e)['obras'] = [{'k': 'academia', 'a': min(5, n + 1), 'total': 50, 'hechos': n * 10, 'ultimo': C.hoy(e).isoformat()}]
            e.update(ciudad_hora=hora, ciudad_estacion=est, ciudad_clima=clima)
            assert _cuadro(e) is None
    C.asegurar(e)['obras'] = []
    for estrenos in ([{'k': 'plaza', 'a': 4}], []):        # la inauguración y la ciudad
        e['animaciones'] = True
        C.asegurar(e)['estrenos'] = estrenos
        _cuadro(e)
        e['animaciones'] = False
        _cuadro(e)
        una = pygame.image.tobytes(screen, 'RGB')
        pygame.time.wait(300)
        _cuadro(e)
        assert pygame.image.tobytes(screen, 'RGB') == una, "sin animaciones todo quieto"

    assert _cuadro(e, _tecla(pygame.K_ESCAPE)) == 'league_screen'
    assert _cuadro(e, _clic(pygame.Rect(S.M.R_VOLVER).center)) == 'league_screen'
    assert len(ayuda.items('ciudad_screen', e)) == 6
    assert any(p[2] == 'ciudad_screen' for p in salto_rapido.PANTALLAS)
    import main
    assert main.MODULOS_PANTALLA['ciudad_screen'] == 'alpha_football.ui.ciudad_screen'
    print("  pantalla: teclado, ratón, confirmación, niveles, noche, quieto, ayuda y salto: OK")


def test_perspectiva():
    """Todo fuga al estadio: el bulevar se angosta, ningún edificio lo tapa y los de los lados enseñan su costado."""
    import pygame
    from alpha_football.ui import ciudad_dibujo as D, ciudad_escena as E
    assert E.borde(600) > E.borde(420) * 1.4 > E.borde(260) * 2
    for k, (cx, b, plano) in E.SITIOS.items():
        if k == 'estadio':
            continue
        for nivel in range(1, 6):
            sp = D.sprite(k, nivel, None, (200, 40, 60), (255, 255, 255), E.ESCALA[plano])
            iz, de = cx + sp['dx'], cx + sp['dx'] + sp['img'].get_width()
            medio = E.borde(b) * .8
            assert de <= E.FUGA[0] - medio or iz >= E.FUGA[0] + medio, (k, nivel, iz, de, medio)
            if k in E.PLANOS:
                continue
            lado = E._costado(sp, k, nivel)
            assert (lado is None) == (nivel == 1 or (k, nivel) in E.SIN_COSTADO), (k, nivel)
            if lado:
                usado = lado[0].get_bounding_rect()
                assert usado.w > 40 and usado.h > 30, (k, nivel, usado)
    s = pygame.Surface((D.ANCHO, E.PISO))
    for hora in D.HORAS:
        E.panorama(s, s.get_rect(), dict(equipo=None, uno=(200, 40, 60), dos=(255, 255, 255), niveles=dict.fromkeys(E.SITIOS, 4),
                                         ramas=dict.fromkeys(E.SITIOS, ''), obras=[], adornos=tuple(E.ADORNOS), hora=hora,
                                         estacion='verano', clima='sol', sel='clinica'), 3.0, 14)
    print("  test_perspectiva: OK")


def test_equilibrio():
    """Ni regalado ni imposible: las obras cuestan una tajada seria y el retorno no paga todo en una temporada."""
    for tipo, idx in (('premier', 0), ('premier', 11), ('betplay', 0)):
        e = _e(tipo, idx)
        C.asegurar(e)
        mi = e['mi_equipo']
        base = F.base_ingresos(mi, e['liga'].tipo, 1)
        todo = 0
        for k in C.ORDEN:
            precio = C.costo(e, k)
            todo += precio
            assert 0 < precio <= 0.25 * base, (tipo, k, precio, base)
        parejo(e, 5)
        for k in C.ORDEN:
            C.asegurar(e)['ref'][k] = 3
        mant = C.mantenimiento_anual(e)
        assert 0 < mant < 0.10 * base
        gana = base * F.TAQUILLA_FRAC * (C.factor(e, 'taquilla') - 1) \
            + base * F.PATROCINIO_FRAC * (C.factor(e, 'patrocinio') - 1) \
            + F.ingreso_anual_camisetas(e) * (1 - 1 / C.factor(e, 'camisetas'))
        siguiente = todo
        assert gana < 0.25 * base and siguiente > gana
        print(f"    {mi.nombre}: base {base / 1e6:.1f}M, un nivel más en todo {todo / 1e6:.1f}M, "
              f"+2 en todo da {gana / 1e6:.1f}M/año y cuesta mantener {mant / 1e6:.1f}M/año")
    print("  equilibrio: OK")


if __name__ == '__main__' and len(sys.argv) > 1:          # solo una: python tests/test_ciudad.py test_pantalla
    globals()[sys.argv[1]]()
elif __name__ == '__main__':
    print("test_ciudad")
    test_nivel_tipico_no_cambia_nada()
    test_construir_reglas_y_efectos()
    test_ficha_y_partida_vieja()
    test_partida_vieja_recibe_la_ciudad_de_su_club()
    test_cambiar_de_club()
    test_capataz_y_ayuda()
    test_objetivo_de_la_directiva()
    test_especialidades_encargados_y_parejas()
    test_sucesos()
    test_guardado_y_dos_temporadas()
    test_fallas_de_la_revision()
    test_pantalla()
    test_perspectiva()
    test_equilibrio()
    print("TODO OK")
